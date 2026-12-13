"""Offline tests for fixed, authored fixtures. No client, Docker or model required."""

import os
from pathlib import Path
import runpy
import shutil
import subprocess
import tempfile
import unittest


HERE = Path(__file__).resolve().parent
module = runpy.run_path(str(HERE / "hygiene.py"))


class Submitted(Exception):
    pass


class Fake:
    def __init__(self, *, timeout):
        self.timeout = timeout
        self.commands = []
        self.response = {"returncode": 0, "output": ""}

    def execute(self, action, cwd="", *, timeout=None):
        self.commands.append((action.copy(), cwd, timeout))
        if action["command"] == "echo COMPLETE_TASK_AND_SUBMIT_FINAL_OUTPUT":
            raise Submitted
        return self.response.copy()


class HygieneTests(unittest.TestCase):
    def setUp(self):
        self.t = 10.0
        cls = module["make_environment"](Fake, 2940)
        self.env = cls(timeout=304, clock=lambda: self.t)

    def test_patch_authentication(self):
        with self.assertRaises(ValueError):
            module["_helpers"](module["_PATCH"].read_bytes() + b"\n")

    def test_pipeline(self):
        a = {"command": "false | tail -1", "id": "test"}
        self.env.response = {"returncode": 0, "output": "log\n__DUNNO_PIPESTATUS__=7:0\n"}
        self.t += 20.25
        out = self.env.execute(a, "/app", timeout=304)
        self.assertEqual(out, {"output": "log", "returncode": 7, "pipeline_rc": 7, "seconds_left": 2919})
        self.assertEqual(a["command"], "false | tail -1")
        sent, cwd, timeout = self.env.commands[-1]
        self.assertIn("PIPESTATUS", sent["command"])
        self.assertEqual((sent["id"], cwd, timeout), ("test", "/app", 304))
        self.env.response = {"returncode": 0, "output": "ok\n__DUNNO_PIPESTATUS__=141:0\n"}
        out = self.env.execute(a)
        self.assertNotIn("pipeline_rc", out)
        self.assertEqual(out["returncode"], 0)
        self.env.response = {"returncode": 2, "output": "\n__DUNNO_PIPESTATUS__=0:2\n"}
        self.assertEqual(self.env.execute(a)["returncode"], 2)
        self.assertEqual((self.env.tools, self.env.errors, self.env.pipelines, self.env.pipeline_failures),
                         (3, 2, 3, 1))

    def test_skips_and_submission(self):
        for cmd in ("echo 'a|b'", "true || false", "cat <<EOF\na|b\nEOF", "x | y; echo ${PIPESTATUS[0]}"):
            self.env.execute({"command": cmd})
            self.assertEqual(self.env.commands[-1][0]["command"], cmd)
        with self.assertRaises(Submitted):
            self.env.execute({"command": "echo COMPLETE_TASK_AND_SUBMIT_FINAL_OUTPUT"})
        self.assertEqual((self.env.tools, self.env.errors, self.env.pipelines), (5, 0, 0))
        self.env.cancel()
        with self.assertRaises(RuntimeError):
            self.env.execute({"command": "true"})
        self.assertEqual(self.env.tools, 5)

    def test_two_strikes(self):
        def act(cmd):
            return self.env.execute({"command": cmd})
        self.assertNotIn("stall_warning", act("sleep 1"))
        self.assertIn("sleep/poll", act("sleep 2")["stall_warning"])
        self.assertNotIn("stall_warning", act("true"))
        self.env.response = {"returncode": 124, "output": ""}
        self.assertNotIn("stall_warning", act("check a"))
        self.assertNotIn("stall_warning", act("check b"))
        self.t += 4000
        out = act("check    b")
        self.assertIn("timeouts", out["stall_warning"])
        self.assertEqual(out["seconds_left"], 0)
        self.assertEqual((self.env.warnings, self.env.stall_warnings, self.env.errors), (2, 2, 3))

    def test_temporary_index(self):
        # Git Bash on Windows avoids launching the WSL executable named bash.exe.
        bash = (Path(os.environ["ProgramFiles"]) / "Git/bin/bash.exe" if os.name == "nt"
                else Path("/bin/bash"))
        git = shutil.which("git")
        if not bash.is_file() or not git:
            self.skipTest("Git and Bash needed only for the temporary index fixture")
        # A Windows checkout mounted under WSL can have a different owner.
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            work = root / "repo"
            work.mkdir()
            env = {k: v for k, v in os.environ.items()
                   if k.upper() in {"PATH", "SYSTEMROOT", "WINDIR", "COMSPEC", "PATHEXT"}}
            env.update(HOME=name, TEMP=name, TMP=name, TMPDIR=name, GIT_CONFIG_NOSYSTEM="1",
                       GIT_CONFIG_GLOBAL=os.devnull, GIT_TERMINAL_PROMPT="0")

            def invoke(*args):
                return subprocess.run(args, cwd=work, env=env, check=True, timeout=15,
                                      capture_output=True).stdout

            invoke(git, "init", "-q", "--template=")
            tracked = work / "tracked.txt"
            tracked.write_bytes(b"old\n")
            invoke(git, "add", "tracked.txt")
            invoke(git, "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
                   "commit", "-qm", "baseline")
            tracked.write_bytes(b"staged\n")
            invoke(git, "add", "tracked.txt")
            tracked.write_bytes(b"final\n")
            (work / "new.txt").write_bytes(b"untracked\n")
            index = work / ".git/index"
            locked = work / ".git/index.lock"
            locked.write_bytes(b"reserved")
            before = index.read_bytes()
            capture = module["capture_command"]()
            self.assertTrue(capture.startswith("cd /app && "))
            # Keep all temporary indexes in this fixture, including on Linux.
            scoped = capture.replace("cd /app && ", "cd . && ", 1)
            scoped = scoped.replace("/dev/shm/", "../").replace("/tmp/", "../")
            diff = invoke(str(bash), "--noprofile", "--norc", "-c", scoped)
            self.assertIn(b"+untracked", diff)
            self.assertIn(b"+final", diff)
            self.assertNotIn(b"+staged", diff)
            self.assertEqual(index.read_bytes(), before)
            self.assertEqual(locked.read_bytes(), b"reserved")
            self.assertFalse(list(root.glob("dunno_idx.*")))


if __name__ == "__main__":
    unittest.main()
