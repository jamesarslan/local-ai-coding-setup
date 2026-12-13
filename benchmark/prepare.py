"""Verify the frozen public IDs, then optionally pull images or run isolated controls."""
import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tomllib

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
if __name__ == "__main__":
    sys.modules["prepare"] = sys.modules[__name__]
RUN = Path(os.environ.get("HARD51_HOME", "."))
OUT = RUN / "receipts"
V2 = RUN / "scale/v2"
CONFIG = RUN / "mini_local.yaml"
PROFILE = os.environ.get("HARD51_PROFILE", "medium")
MAX = PROFILE == "max-1.0.2"
PROTOCOL = HERE.parent / ("results/hard51-max/PROTOCOL.md" if MAX else "results/hard51/evidence/PROTOCOL.md")
PROTOCOL_SHA = ("11470959738c21a17df42b19adf0b1f4af89c007b83c59f96310b56cc552e2b7" if MAX else
                "c71add343f5904133c7fb071f01370d6e8c09703518fdae749cba901d816c097")
PREFIX = "ghcr.io/scaleapi/swe-bench_pro-v2@"
REV = "66f92766bba642462d4bbe5479e83f91f9211862"
IDS_SHA = "6e35e84708a26443e1746ae928940555a3188654c90f3a2eb691f4f699482bd1"
LOCK_SHA = "374671e48b91a955d877d3c14a268ece82d53e82a1e14bc4903d050a0bb74f0c"
TEMPLATE_SHA = ("72cf2817ba90934d590f1875ae87510e35cdf8c0bf1fc15e10a600e616c6d4cd" if MAX else
                "a325cd3d7edd34d5ba35441cec28881dbc04e5910bcb4c62b520de542030e7d2")


def require(value, message):
    if not value:
        raise RuntimeError(message)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def save(path, data):
    path.parent.mkdir(exist_ok=True, parents=True)
    with path.open("x") as f:
        json.dump(data, f, indent=2)
        f.write("\n")
        f.flush()
        os.fsync(f.fileno())


require(PROFILE in {"medium", "max-1.0.2"}, "HARD51_PROFILE must be medium or max-1.0.2")
require(sha(HERE / "images.json") == LOCK_SHA, "Modified image lock")
MANIFEST = json.loads((HERE / "images.json").read_bytes())
IDS = list(MANIFEST)
require(len(IDS) == 51 and hashlib.sha256(("\n".join(IDS) + "\n").encode()).hexdigest() == IDS_SHA,
        "Unexpected task IDs or ordering")
require(all(re.fullmatch("sha256:[0-9a-f]{64}", m["digest"]) for m in MANIFEST.values()), "Image digest")


def self_test(evidence=None):
    import grading
    require(len(IDS) == 51 and all(grading.IMAGE + m["digest"] == PREFIX + m["digest"]
                                   for m in MANIFEST.values()), "Registry")
    for reward, status, expected in ((1, "PASSED", "tests"), (0, "FAILED", "tests"),
                                     (1, "FAILED", "reward_mismatch"), (0, None, "no_tests")):
        row = dict(reward=reward, verifier_rc=1 - reward, apply_rc=0, parsed=None)
        raw = dict(tests=[dict(name="example", status=status)] if status else [])
        require(grading._classify(row, raw, {"example"}, False) == expected, "Grade validation")
        require(grading._classify(dict(row, apply_rc=1), raw, {"example"}, False) == "apply_error",
                "Application failure")
    print("Verified 51 locked IDs, image references and synthetic grading checks.")
    if evidence:
        with evidence.open(encoding="utf-8-sig", newline="") as f:
            rows = list(csv.DictReader(f))
        require([r["task"] for r in rows] == IDS, "Evidence ordering")
        require(all(r["image_digest"] == MANIFEST[r["task"]]["digest"] and int(r["index"]) == i
                    and r["outcome"] in ("solved", "failed", "unresolved") for i, r in enumerate(rows, 1)),
                "Evidence identity")
        for r in rows:
            require(0 <= int(r["required_passed"]) <= int(r["required_seen"]) <= int(r["required"])
                    and int(r["required"]) > 0, "Inconsistent required test counts")
            if r["outcome"] == "unresolved":
                require(r["source"] == "diagnostic", "Unverified row must stay separate")
                continue
            require(r["gold_reward"] == "1" and r["empty_reward"] == "0"
                    and r["source"] in ("original", "staged"), "Unexpected controls")
            require((r["outcome"] == "solved") == (r["replay_reward"] == "1")
                    == (r["replay_grade"] == "tests" and r["required_passed"] == r["required"]),
                    "Inconsistent replay result")
        print("Published outcomes", {v: sum(r["outcome"] == v for r in rows)
                                     for v in ("solved", "failed", "unresolved")})
        print("Additional solves after staging", [int(r["index"]) for r in rows
              if r["outcome"] == "solved" and r["original_replay_reward"] != "1"])


def validate():
    import grading
    require(sys.platform == "linux" and RUN.is_absolute() and RUN.is_dir() and RUN.resolve() == RUN
            and not RUN.is_relative_to(HERE.parent) and RUN.stat().st_uid == os.getuid()
            and RUN.stat().st_mode & 0o077 == 0, "Set HARD51_HOME to a private 0700 Linux directory outside the repo")
    # Keep both Docker clients on the local daemon and away from ambient proxy/registry credentials.
    for key in list(os.environ):
        if key.startswith("DOCKER_") or key.lower().endswith("_proxy"):
            del os.environ[key]
    os.environ.update(DOCKER_HOST="unix:///var/run/docker.sock", DOCKER_CONFIG=str(RUN/"docker"),
                      MSWEA_CONFIG_DIR=str(RUN/"agent"), PATH="/usr/bin:/bin", HOME=str(RUN))
    for folder in (OUT, RUN/"docker", RUN/"agent"):
        folder.mkdir(exist_ok=True, mode=0o700)
        require(folder.resolve() == folder, "Unexpected workspace link")
    require(sha(CONFIG) == TEMPLATE_SHA, "Unexpected prompt template")
    require(sha(PROTOCOL) == PROTOCOL_SHA,
            "Unexpected original protocol. Use the repository checkout with LF line endings.")
    if MAX:
        require(sha(RUN/"host_mini_swe_try_finally.patch") ==
                "423c394de2f63fe8ae7ec6177eb43cc9f306c233e430f30afb434deed4b9500a",
                "Expected the original DUNNO v1.0.2 patch for the helper definitions")
    for folder in (OUT/"tasks", RUN/"attempts"):
        for path in folder.glob("*.json" if folder.parent == OUT else "*/attempt.json"):
            record = json.loads(path.read_bytes())
            require(record["protocol_sha256"] == PROTOCOL_SHA and record["config_sha256"] == TEMPLATE_SHA,
                    "Incompatible earlier attempt. Use a separate HARD51_HOME for each profile.")
    require(subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=V2, text=True).strip() == REV,
            "Scale revision")
    require(sha(V2/"SHA256SUMS") == grading.CHECKSUMS and sha(V2/"hard51_ids.txt") == IDS_SHA,
            "Unexpected Scale lock")
    files = {name: h for h, name in (line.split("  ", 1) for line in (V2/"SHA256SUMS").read_text().splitlines())}
    for task in IDS:
        d = V2/"tasks"/task
        present = [f for f in d.rglob("*") if f.is_file()]
        require(len(present) == 10 and all(f.resolve() == f and sha(f) == files.get(f.relative_to(V2).as_posix())
                                           for f in present), "Unexpected task files " + task)
        meta = tomllib.loads((d/"task.toml").read_text())
        require(meta["agent"]["timeout_sec"] == 3000 and meta["agent"]["network_mode"] == "no-network"
                and meta["environment"]["docker_image"] == PREFIX[:-1] + ":" + task, "Environment")


def report():
    """Conservative first-pass count only. Never infer a score for a blocked verifier."""
    groups = {"solved": [], "failed": [], "review": []}
    for i, task in enumerate(IDS, 1):
        state = "review"
        paths = [OUT / kind / f"{i:02}.json" for kind in ("controls", "tasks")]
        if all(p.is_file() for p in paths):
            c, r = (json.loads(p.read_bytes()) for p in paths)
            cp = RUN / "attempts" / f"{i:02}" / "model.patch"
            require(c["task"] == r["task"] == task and c["index"] == r["index"] == i
                    and r["patch_sha256"] == r["replay"]["patch_sha256"] == sha(cp),
                    f"Mismatched receipt or patch on task {i}")
            grades = [c["empty"], c["gold"], r["replay"]]
            require(all(g["network"] == "none" and g["task"] == task and g["image_digest"] == MANIFEST[task]["digest"]
                        and g["required"] == r["replay"]["required"] > 0 for g in grades), "Grader identity")
            if (c["valid"] and not c["empty"]["passed"] and c["gold"]["passed"] and r["responses"] > 0
                    and all(g["grade"] == "tests" and g["required_seen"] > 0 and g["reward"] in (0, 1)
                            and g["verifier_rc"] == 1 - g["reward"]
                            and g["passed"] == (g["reward"] == 1) == (g["required_passed"] == g["required"])
                            for g in grades)):
                state = "solved" if r["replay"]["passed"] else "failed"
        groups[state].append(i)
    print("Strict offline first pass", {k: len(v) for k, v in groups.items()})
    print("Missing or needs review", groups["review"])


def wait_image(i):
    ref = PREFIX + MANIFEST[IDS[i-1]]["digest"]
    fmt = "{{.Os}}/{{.Architecture}}"
    actual = subprocess.check_output(["docker", "image", "inspect", "--format", fmt, ref], text=True, timeout=60)
    require(actual.strip() == "linux/amd64", "Expected Linux AMD64")
    require(shutil.disk_usage(RUN).free > 55 * 2**30, "Low workspace disk space")
    return ref


def controls(i):
    import grading
    task = IDS[i-1]
    dest = OUT/"controls"/f"{i:02}.json"
    require(not dest.exists(), "Control already exists. Choose a new range.")
    result = dict(task=task, index=i, grader=sha(HERE/"grading.py"))
    for name in ("empty", "gold"):
        folder = RUN/"controls"/f"{i:02}"/name
        result[name] = grading.grade(task, name, folder)
    result["valid"] = (not result["empty"]["passed"] and result["gold"]["passed"] and
                       result["gold"]["grade"] == result["empty"]["grade"] == "tests")
    save(dest, result)
    print("Control", i, "valid" if result["valid"] else "needs review", flush=True)


def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    cmd = parser.add_subparsers(dest="action", required=True)
    cmd.add_parser("self-test").add_argument("--evidence", type=Path)
    cmd.add_parser("check")
    cmd.add_parser("report")
    for name in ("pull", "controls"):
        p = cmd.add_parser(name)
        p.add_argument("first", type=int)
        p.add_argument("last", type=int)
    args = parser.parse_args()
    if args.action == "self-test":
        return self_test(args.evidence)
    validate()
    print(f"Verified 51 task packages, image lock and DUNNO prompt template for {PROFILE}.")
    if args.action == "check":
        return
    if args.action == "report":
        return report()
    require(1 <= args.first <= args.last <= 51, "Expected inclusive range 1..51")
    for i in range(args.first, args.last+1):
        if args.action == "pull":
            ref = PREFIX + MANIFEST[IDS[i-1]]["digest"]
            subprocess.run(["docker", "pull", "--platform=linux/amd64", ref], check=True)
        wait_image(i)
        if args.action == "controls":
            controls(i)


if __name__ == "__main__":
    main()
