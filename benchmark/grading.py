"""Offline Scale HARD-51 controls and grading. Only fresh replay is authoritative.

Run on the WSL Docker host. Never expose the host model endpoint, credentials,
Docker socket or host directories to a task. Live results are diagnostic only.
"""
import ast
import hashlib
import json
import os
from pathlib import Path
import re
import selectors
import subprocess
import time
import uuid


from prepare import RUN as ROOT, MANIFEST
V2 = ROOT / "scale/v2"
IMAGE = "ghcr.io/scaleapi/swe-bench_pro-v2@"
CHECKSUMS = "9d84f8507c89241d42d8b3ef911600a1ec75dbbb32687ce9b45b93318502c0bd"
DOCKER = ("/usr/bin/docker", "--host", "unix:///var/run/docker.sock")
ENV = {"PATH": "/usr/local/bin:/usr/bin:/bin", "HOME": "/nonexistent", "LANG": "C.UTF-8"}
APPLY = ("cd /app 2>/dev/null || cd /testbed; git apply --verbose /tmp/replay.patch "
         "|| git apply --3way /tmp/replay.patch || patch --fuzz=3 -p1 -i /tmp/replay.patch")
STATS = ("cd /app 2>/dev/null || cd /testbed; git --no-pager diff --stat | tail -n 40; "
         "echo ---; git status --short | wc -l")
GO_ERROR = re.compile(
    rb"module lookup disabled|missing go\.sum entry|no required module provides package|"
    rb"cannot find module providing package|(?:proxy\.golang\.org|sum\.golang\.org|go: [^\n]+)"
    rb"[^\n]{0,800}(?:dial tcp|no such host|network is unreachable|unable to access|"
    rb"connection refused|temporary failure in name resolution)", re.I)
SENSITIVE = re.compile(rb"(?im)^.*(?:authorization:|bearer\s|(?:api[_-]?key|password|"
                       rb"access[_-]?token|secret)\s*[:=]|(?:hf_|sk-)[a-zA-Z0-9_-]{20,}).*$")


def _validate(task):
    sums = (V2 / "SHA256SUMS").read_bytes()
    if hashlib.sha256(sums).hexdigest() != CHECKSUMS:
        raise ValueError("Unexpected Scale checkout")
    checks = {name: h for h, name in (line.split("  ", 1) for line in sums.decode().splitlines())}
    def checked(path):
        if path.resolve() != path or hashlib.sha256(path.read_bytes()).hexdigest() != checks[path.relative_to(V2).as_posix()]:
            raise ValueError("Unexpected verifier file")
    checked(V2 / "hard51_ids.txt")
    ids = (V2 / "hard51_ids.txt").read_text().split()
    images = MANIFEST
    if task not in ids or len(ids) != 51 or len(set(ids)) != 51 or set(ids) != set(images):
        raise ValueError("Unexpected task or image manifest")
    digest = images[task]["digest"]
    if not re.fullmatch(r"sha256:[a-f0-9]{64}", digest):
        raise ValueError("Invalid image digest")
    folder = V2 / "tasks" / task
    for subdir in ("tests", "solution"):
        d = folder / subdir
        prefix = d.relative_to(V2).as_posix() + "/"
        files = list(d.iterdir())
        if {f.relative_to(V2).as_posix() for f in files} != {x for x in checks if x.startswith(prefix)}:
            raise ValueError("Unexpected verifier contents")
        for path in files:
            checked(path)
    cfg = json.loads((folder / "tests/config.json").read_bytes())
    required = set()
    for field in ("fail_to_pass", "pass_to_pass"):
        tests = cfg[field]
        if isinstance(tests, str):
            try:
                tests = json.loads(tests)
            except json.JSONDecodeError:
                tests = ast.literal_eval(tests)
        if not isinstance(tests, list) or not all(isinstance(t, str) and t for t in tests):
            raise ValueError("Bad required test list")
        required.update(tests)
    if not required:
        raise ValueError("Empty required test list")
    return folder, digest, required


def _docker(*args, timeout=60, limit=2**20):
    """Bound even hostile log streams. Only host-to-container uploads use cp."""
    data = bytearray()
    deadline = time.monotonic() + timeout
    with subprocess.Popen([*DOCKER, *args], env=ENV, stdin=subprocess.DEVNULL,
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT) as proc:
        try:
            with selectors.DefaultSelector() as selector:
                selector.register(proc.stdout, selectors.EVENT_READ)
                while True:
                    if not selector.select(max(0, deadline - time.monotonic())):
                        raise TimeoutError
                    chunk = os.read(proc.stdout.fileno(), 65536)
                    if not chunk:
                        break
                    if len(data) <= limit:
                        data.extend(chunk[:limit + 1 - len(data)])
            rc = proc.wait(timeout=max(0, deadline - time.monotonic()))
        finally:
            if proc.poll() is None:
                proc.kill()
    return rc, bytes(data)


def _classify(row, raw, required, go_error):
    tests = raw.get("tests") if isinstance(raw, dict) else None
    if isinstance(tests, list) and all(
        isinstance(t, dict) and isinstance(t.get("name"), str)
        and isinstance(t.get("status"), str) for t in tests
    ):
        names = {t["name"] for t in tests}
        passed = {t["name"] for t in tests if t["status"] == "PASSED"}
        row.update(parsed=len(tests), passed_tests=len(passed), required_seen=len(required & names),
                   required_passed=len(required & passed))
    if row["apply_rc"] not in (0, None):
        return "apply_error"
    if go_error and row["reward"] != 1:
        return "go_dependencies_missing"
    if row["reward"] not in (0, 1) or row["verifier_rc"] != 1 - row["reward"]:
        return "verifier_error"
    if row["parsed"] is None:
        return "verifier_error"
    if not row["parsed"] or not row["required_seen"]:
        return "no_tests"
    if (row["required_passed"] == len(required)) != bool(row["reward"]):
        return "reward_mismatch"
    return "tests"


def grade(task: str, kind: str, out: Path, patch: Path | None = None,
          live: str | None = None) -> dict:
    """Grade in a fresh offline image except for a caller-owned diagnostic live trial."""
    if kind not in ("empty", "gold", "live", "replay") or (live is not None) != (kind == "live"):
        raise ValueError("Invalid control type or live container")
    if live is not None and not re.fullmatch("[0-9a-f]{64}", live):
        raise ValueError("A full live container ID is required")
    if patch is not None and (kind != "replay" or patch.is_symlink() or not patch.is_file()):
        raise ValueError("Invalid source patch")
    folder, digest, required = _validate(task)
    out.mkdir(mode=0o700, parents=True, exist_ok=True)
    if out.is_symlink() or any(out.iterdir()):
        raise ValueError("Use a new private grading directory")
    os.chmod(out, 0o700)
    start = time.monotonic()
    row = dict(task=task, kind=kind, image_digest=digest, network="none",
               passed=False, grade="infra_error", apply_rc=None, verifier_rc=None,
               reward=None, required=len(required), required_passed=0, required_seen=0,
               parsed=None, passed_tests=0, patch_sha256=None)
    cid = live
    phase = "prepare"
    with (out / "verifier.log").open("xb") as log:
        def run(*args, timeout=60, check=True, limit=2**20, record=True):
            rc, data = _docker(*args, timeout=timeout, limit=limit)
            if record or (check and rc):
                log.write(f"\n[{phase}] rc={rc}\n".encode() + SENSITIVE.sub(b"[redacted]", data[:limit]))
                if len(data) > limit:
                    log.write(b"\n[truncated]\n")
                log.flush()
            if check and rc:
                raise RuntimeError("Docker command failed")
            return rc, data

        def execute(*args, **kw):
            return run("exec", "--workdir", "/", cid, *args, **kw)

        try:
            if live is None:
                phase = "create"
                _, data = run("create", "--pull=never", "--network=none", "--cpus=1",
                              "--memory=4g", "--pids-limit=1024", "--security-opt=no-new-privileges",
                              "--label", "inkling.hard51.grader=" + uuid.uuid4().hex,
                              "--entrypoint", "/bin/bash", IMAGE + digest, "-c", "exec sleep 3900")
                full_id = data.strip().splitlines()[-1].decode("ascii")
                if not re.fullmatch("[0-9a-f]{64}", full_id):
                    raise ValueError("Invalid Docker container ID")
                cid = full_id
                phase = "start"
                run("start", cid)
            phase = "isolation"
            fmt = ("{{.Id}}|{{.Config.Image}}|{{.HostConfig.NetworkMode}}|{{.HostConfig.Privileged}}"
                   "|{{len .Mounts}}|{{.State.Running}}|{{json .HostConfig.SecurityOpt}}")
            _, state = run("inspect", "--type", "container", "--format", fmt, cid, record=False)
            fields = state.decode().strip().split("|")
            if (len(fields) != 7 or fields[:6] != [cid, IMAGE + digest, "none", "false", "0", "true"]
                    or not any(x in json.loads(fields[-1]) for x in ("no-new-privileges", "no-new-privileges:true"))):
                raise ValueError("Unexpected verifier container")

            if kind == "gold":
                phase = "gold"
                run("cp", str(folder / "solution"), cid + ":/solution")
                row["apply_rc"], _ = execute("/bin/bash", "/solution/solve.sh", timeout=300, check=False)
            elif kind == "replay":
                phase = "replay"
                row["patch_bytes"] = patch.stat().st_size if patch is not None else 0
                if patch is not None:
                    with patch.open("rb") as f:
                        row["patch_sha256"] = hashlib.file_digest(f, "sha256").hexdigest()
                if row["patch_bytes"]:
                    run("cp", str(patch.resolve()), cid + ":/tmp/replay.patch")
                    row["apply_rc"], _ = execute("/bin/bash", "-c", APPLY, timeout=300, check=False)
                    execute("/bin/bash", "-c", STATS, timeout=120, check=False)

            phase = "install_tests"
            # Do not accept stale rewards, installed tests or preexisting parser output.
            execute("/bin/bash", "-ec",
                    "rm -rf -- /tests /logs/verifier /tmp/output.json; mkdir -p /logs/verifier")
            run("cp", str(folder / "tests"), cid + ":/tests")
            phase = "author_verifier"
            row["verifier_rc"], output = execute("/bin/bash", "/tests/test.sh", timeout=3000, check=False)
            phase = "evidence"
            rc, reward = execute("cat", "/logs/verifier/reward.txt", timeout=10, limit=32, check=False)
            if not rc and reward.strip() in (b"0", b"1"):
                row["reward"] = int(reward)
            limit = 16 * 1024**2
            rc, data = execute("cat", "/logs/verifier/output.json", timeout=15, limit=limit,
                               check=False, record=False)
            raw = None
            if not rc and len(data) <= limit:
                (out / "output.json").write_bytes(SENSITIVE.sub(b"[redacted]", data))
                try:
                    raw = json.loads(data)
                except (ValueError, UnicodeDecodeError):
                    pass
            go_error = bool(GO_ERROR.search(output))
            if row["reward"] != 1:
                for stream in ("stderr", "stdout"):
                    _, text = execute("cat", "/logs/verifier/run-script-" + stream + ".txt",
                                      timeout=20, check=False)
                    go_error |= bool(GO_ERROR.search(text))
            row["grade"] = _classify(row, raw, required, go_error)
            row["passed"] = row["grade"] == "tests" and row["reward"] == 1
        except Exception as exc:
            row.update(grade="timeout" if isinstance(exc, (TimeoutError, subprocess.TimeoutExpired))
                       else "infra_error", phase=phase, error_type=type(exc).__name__)
        finally:
            if live is None and cid:
                phase = "cleanup"
                try:
                    run("rm", "-f", "-v", cid, timeout=45)
                except Exception:
                    row.update(passed=False, grade="cleanup_error", remaining_container=cid)
    row["elapsed_sec"] = round(time.monotonic() - start, 3)
    (out / "grade.json").write_text(json.dumps(row, indent=2) + "\n", encoding="utf-8")
    return row
