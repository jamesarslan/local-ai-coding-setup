"""Verify the frozen public HARD-51 evidence with Python 3.11+ and no network.

    python -I -B verify.py [BUNDLE] [--allow-partial] [--medium-csv FILE]

Checks internal consistency and file hashes. Independent reproduction still
requires the private attempt artifacts, verified task images and inference.
A self-contained checksums file is not a signature. Compare its digest to a
separately obtained publication digest before trusting a downloaded copy.

The Windows Update restart interrupted two attempts. Launch 1 retains the
wrapper's failed status and zero counters. Its call totals are separately
recovered from the Docker log. Only the new captures of tasks 38 and 39
can be graded. Summary attempt_totals omit the two interrupted starts,
while observed_starts, observed_output_tokens and engine_counts include them.
Launch wall time sums the two runs and excludes downtime.
"""
import argparse
from collections import Counter
import csv
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import re
import sys


N = 51
IDS = tuple(range(1, N + 1))
FORMAT = "hard51-evidence-v2"
STAGED = {14: "compile_rejection", 15: "compile_rejection", 17: "staged_import_not_declared",
          18: "staged_import_not_declared", 22: "tests", 24: "tests", 28: "unresolved",
          40: "compile_rejection", 51: "tests"}
SETTINGS = dict(release="1.0.2", revision="7865a7d5a0988df875aa66b057668babf30d4101", variant="Derisked",
                precision="B_ring", patches="2a7af968d797", host_gib=28, compact=210000, context=262144,
                parallel=4, workers=2, seed=113, temperature=1, effort="max", reasoning="max",
                max_tokens=65536, command_timeout=300,
                sha256="b1156b5d53ddabf927a8e3f209eebc5da610d2b90ed8c14a6a945b78080bef21",
                drafter="217980ab00d116693fa5946df7bbfd967caf5fac1f529afd541fbd470ddb54ee")
PLAN = dict(benchmark="SWE-bench Pro V2 HARD-51", revision="66f92766bba642462d4bbe5479e83f91f9211862",
            checkpoint="Blackfrost Inkling-2-Mini-Derisked", adapter=False, gpu="1 x RTX 5090",
            agent="mini-swe-agent 2.4.6", tool="Bash", task_network="none", verifier_network="none",
            cpus=1, memory_gib=4, graded_captures_per_task=1, soft_limit_s=2940, hard_limit_s=3000,
            restart="Windows Update interrupted tasks 38 and 39 before patch capture. Resume from 38.",
            recovery_source="Docker log for launch 1. Wrapper counts retained in launches.",
            api_timeout_s=600, top_p=1, top_k=0, engine="DUNNO Minimal", decoding="DFlash2",
            baseline="Inkling-2-Mini with Harness Hub, DUNNO 1.0.0, medium, 60s commands")
CODE = {
    "run.py": "a160d83c4e37fb34d00d5273baa2c1808a5ce3b5e263613860f8e1b3af153d92",
    "prepare.py": "6e3c32c32b7458ad32e5f5338410767b6d104f042069471c0acaf6c4bb4ff603",
    "grading.py": "4b72bc24bf804a8704001c0a2d5cf802e87f9f00bbf4f3416ffb7df5d587c3fa",
    "hygiene.py": "e9cc3360e85f32a19b133fed6e748d0c89fa2b08438d023560c8d32d192fa4ae",
    "temporary.yml": "8a4bf0dddb96fc5d40ab1f0d4e57d4026f8304e3fb93e203a3bc526c662dd013",
}
PINS = dict(
    official_ids="6e35e84708a26443e1746ae928940555a3188654c90f3a2eb691f4f699482bd1",
    scale_checksums="9d84f8507c89241d42d8b3ef911600a1ec75dbbb32687ce9b45b93318502c0bd",
    image_manifest="7e62b9d828feee88b7a05e4f7395e82df3141a56219f96f940aabd0bf0b117ae",
    medium_csv="4308ff9a94e92bea9c9c3d1cded37a504356e3aa1cbdb397ab7b848ab63e2875",
    medium_projection="05d67573a30fc0490d71cf6d64f97256763be1b5227af6717496532afaffaa4e",
    raw_control_receipts="bba62fe19583f555a43ca857946b69703f5c3c3fde08bbf8010341e5dd7c6d53",
    control_projection="5965f56bf457907dc9dfba62df4db847a0dbd1fb44f23366dffcbdf60fda0444",
    protocol="11470959738c21a17df42b19adf0b1f4af89c007b83c59f96310b56cc552e2b7",
    template="72cf2817ba90934d590f1875ae87510e35cdf8c0bf1fc15e10a600e616c6d4cd",
    host_patch="423c394de2f63fe8ae7ec6177eb43cc9f306c233e430f30afb434deed4b9500a",
    launcher="e1608c2083a35cbe9c806da0451cee4ae407017f6f7f14c82b18f51bb0f23f22",
    frozen_recheck="4bb2bbe4e616e093cb3ac27159b2a04f24d12ea3ee210cdbfe1a222a660f1782",
    review="4b9f543fcc7f08f2b2c9a32b046c3a3c91700f1763c85c7eeb69ef86985ada82",
    recovery="b0391fd33f24f9169bb4cf83ba08338145f4b6945e6049ec8c9b319aa6216d1b",
    interruption="71993c6d0482bd31fa90fc72e1bb5c789196d5c823fa2089ba0c58ad9ef06bf6",
    interrupted_launch_projection="aa6a011e4b47dc78793588b1724101d77c1dd50f73eaa825e217dadfe89e54db",
    retained_row_projection="29152789b7fe600fdeaf1a31ef314bdcfe0dad061f643f4802c597165818ec1b",
    **{k.split(".")[0]: v for k, v in CODE.items()})
SCOPE = ("Offline consistency check of selected metadata and SHA-256 commitments. "
         "These records alone cannot prove inference, patch contents or test execution.")
COHORT = ("index", "task", "image_digest", "prompt_sha256", "required", "medium")
GRADES = {"tests", "no_tests", "go_dependencies_missing", "apply_error", "verifier_error",
          "reward_mismatch", "timeout", "infra_error", "cleanup_error"}
CONTROL_TYPES = {"tests", "identical reviewed rejection", "same reviewed rejection (raw Jest outcomes)",
                 "same reviewed rejection (order ignored)", "manual_rejection", "unresolved",
                 "compile_rejection", "staged_import_not_declared", "pending"}
AGENT_COUNTS = ("elapsed_ms tools tool_errors requests responses output_tokens input_tokens peak_input "
                "length_limits api_wait_ms pipelines pipeline_failures stall_warnings patch_bytes").split()
STATUS = {"Submitted", "Timeout", "TimeExceeded", "Error", "LimitsExceeded", "WallTimeLimitExceeded"}
STATES = ("solved", "failed", "unresolved", "review", "pending")


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def commit(x):
    return digest(json.dumps(x, sort_keys=True, separators=(",", ":"), allow_nan=False).encode())


def ms(value):
    d = Decimal(str(value)) * 1000
    check(d.is_finite() and d == int(d) and d >= 0, "Invalid millisecond resolution")
    return int(d)


def medium_row(r):
    # The raw-row commitment covers the original CSV mapping, including fields omitted here.
    medium = dict(outcome=r["outcome"], passed=int(r["required_passed"]), seen=int(r["required_seen"]),
                  output_tokens=int(r["output_tokens"]), tools=int(r["tools"]), tool_errors=int(r["tool_errors"]),
                  elapsed_ms=ms(r["elapsed"]), row_sha256=commit(r), task_sha256=r["run_receipt_sha256"],
                  controls_sha256=r["control_sha256"], supplement_sha256=r["supplement_sha256"] or None,
                  cache_sha256=r["cache_manifest_sha256"] or None)
    return dict(index=int(r["index"]), task=r["task"], image_digest=r["image_digest"],
                prompt_sha256=r["prompt_sha256"], required=int(r["required"]), medium=medium)


def medium_file(path):
    check(digest(path.read_bytes()) == PINS["medium_csv"], "Unexpected previous CSV bytes")
    with path.open(newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    check(commit([medium_row(r) for r in rows]) == PINS["medium_projection"], "Previous rows differ")
    return rows


def keys(obj, fields):
    check(type(obj) is dict and set(obj) == set(fields.split()), "Unexpected or missing fields")


def hashes(*values):
    check(all(type(x) is str and re.fullmatch("[a-f0-9]{64}", x) for x in values), "Invalid SHA-256")


def counts(*values):
    check(all(type(x) is int and 0 <= x < 2**53 for x in values), "Invalid nonnegative count")


def grade(g, row, kind):
    keys(g, "grade passed reward apply_rc verifier_rc required_seen required_passed parsed passed_tests "
            "elapsed_ms raw_sha256 patch_sha256")
    hashes(g["raw_sha256"])
    check(g["grade"] in GRADES and type(g["passed"]) is bool, "Invalid grade fields")
    check(g["patch_sha256"] == (row["attempt"]["patch_sha256"] if kind == "fresh" else None),
          "Unexpected patch identity")
    for field in ("apply_rc", "verifier_rc", "reward"):
        n = g[field]
        check(n is None or (type(n) is int and -255 <= n <= 255), "Invalid exit status")
    counts(g["elapsed_ms"], g["required_seen"], g["required_passed"])
    check(0 <= g["required_passed"] <= g["required_seen"] <= row["required"], "Impossible test counts")
    if g["parsed"] is not None:
        counts(g["parsed"], g["passed_tests"])
        check(g["required_seen"] <= g["parsed"] and g["required_passed"] <= g["passed_tests"] <= g["parsed"],
              "Inconsistent parsed tests")
    else:
        check(g["passed_tests"] in (None, 0) and g["required_seen"] == 0, "Unparsed tests")
    check(g["passed"] == (g["grade"] == "tests" and g["reward"] == 1), "Inconsistent pass flag")
    if g["grade"] == "tests":
        check(g["required_seen"] > 0 and g["reward"] in (0, 1) and g["verifier_rc"] == 1 - g["reward"]
              and g["passed"] == (g["required_passed"] == row["required"]) and g["apply_rc"] in (0, None),
              "Inconsistent raw verdict")


def check_controls(c, row):
    keys(c, "receipt_sha256 empty gold")
    hashes(c["receipt_sha256"])
    grade(c["empty"], row, "empty")
    grade(c["gold"], row, "gold")


def check_attempt(a):
    keys(a, " ".join(AGENT_COUNTS) + " status attempt_id_sha256 patch_sha256 receipt_sha256 capture_sha256 usage_sha256")
    hashes(*(a[k] for k in a if k.endswith("_sha256")))
    counts(*(a[k] for k in AGENT_COUNTS))
    check(a["status"] in STATUS and 0 < a["responses"] <= a["requests"]
          and a["length_limits"] <= a["responses"] and a["peak_input"] <= a["input_tokens"]
          and a["output_tokens"] <= a["responses"] * SETTINGS["max_tokens"]
          and a["tool_errors"] <= a["tools"] and a["pipeline_failures"] <= a["pipelines"],
          "Inconsistent attempt totals")


def check_row(row, audited):
    keys(row, "index task image_digest prompt_sha256 required medium controls attempt live fresh staged decision")
    decision = row["decision"]
    keys(decision, "outcome basis control manual_sha256 lookup_sha256")
    state, basis, control = (decision[k] for k in ("outcome", "basis", "control"))
    check(state in STATES and control in CONTROL_TYPES, "Unrecognized outcome or control")
    check(not audited or state in STATES[:3], "Incomplete audited row")
    check_controls(row["controls"], row)
    a, s, i = row["attempt"], row["staged"], row["index"]
    if a is None:
        check(state == basis == control == "pending" and row["live"] is row["fresh"] is s is None
              and decision["manual_sha256"] is decision["lookup_sha256"] is None, "Pending row mismatch")
        return
    check_attempt(a)
    grade(row["live"], row, "live")
    grade(row["fresh"], row, "fresh")
    check(row["fresh"]["apply_rc"] != 0 or a["patch_bytes"] > 0, "Empty applied patch")
    c, marked = row["controls"], row["fresh"]
    if s is not None:
        keys(s, "receipt_sha256 cache_sha256 control_sha256 review_sha256 score_eligible supplemental_valid "
                "strict_parsed_controls controls fresh negative")
        hashes(*(s[k] for k in s if k.endswith("_sha256")))
        check_controls(s["controls"], row)
        grade(s["fresh"], row, "fresh")
        check(i in STAGED and s["negative"] == STAGED[i] == control and s["cache_sha256"] == row["medium"]["cache_sha256"]
              and s["control_sha256"] == s["controls"]["receipt_sha256"] and s["supplemental_valid"] is (i != 28)
              and s["strict_parsed_controls"] is (control == "tests"), "Incorrect staged control")
        c, marked = s["controls"], s["fresh"]
        check(s["score_eligible"] is (i != 28 and marked["grade"] == "tests" and
              marked["apply_rc"] == (0 if a["patch_bytes"] else None)), "Inconsistent staged eligibility")
    elif i in STAGED:
        check(not audited and basis == "awaiting_recheck" and state == "review" and control == "pending"
              and decision["manual_sha256"] is decision["lookup_sha256"] is None, "Missing recheck")
        return
    if decision["manual_sha256"] is not None:
        hashes(decision["manual_sha256"])
    if decision["lookup_sha256"] is not None:
        hashes(decision["lookup_sha256"])
        check(i == 17 and basis == "missing_release", "Unexpected registry evidence")
    e, g = c["empty"], c["gold"]
    if i == 43 or control == "same reviewed rejection (raw Jest outcomes)":
        check(i == 43 and control == "same reviewed rejection (raw Jest outcomes)", "Unexpected Jest control")
    if i == 46 or control == "same reviewed rejection (order ignored)":
        check(i == 46 and control == "same reviewed rejection (order ignored)", "Unexpected ordered control")
    accepted = bool(g["passed"] and g["apply_rc"] == 0 and not e["passed"] and e["reward"] == 0
                    and e["verifier_rc"] == 1 and e["apply_rc"] is None)
    if control == "tests":
        accepted &= e["grade"] == "tests" and e["required_passed"] < row["required"]
    elif control == "staged_import_not_declared":
        accepted &= i in (17, 18) and e["grade"] == "go_dependencies_missing"
    elif control == "manual_rejection":
        accepted &= decision["manual_sha256"] is not None
    else:
        accepted &= control not in ("pending", "unresolved") and e["grade"] == "no_tests"
    passing = marked["passed"] and marked["apply_rc"] == 0 and a["patch_bytes"] > 0
    if i == 28:
        check(state == "unresolved" and basis == "diagnostic" and control == "unresolved" and not s["score_eligible"],
              "Diagnostic task cannot receive credit")
    elif state == "solved":
        check(accepted and passing and basis == "tests" and (s is None or s["score_eligible"]), "Unsupported solve")
    elif state == "failed":
        check(accepted and not passing and marked["reward"] == 0 and marked["verifier_rc"] == 1,
              "Unsupported failure")
        if basis == "tests":
            check(marked["grade"] == "tests" and (s is None or s["score_eligible"]), "Unverified test failure")
        elif basis == "missing_release":
            check(i == 17 and marked["grade"] == "go_dependencies_missing" and decision["lookup_sha256"] is not None,
                  "Missing dependency evidence")
        else:
            check(basis == "manual" and decision["manual_sha256"] is not None, "Unreviewed failure")
    else:
        check(state in ("review", "unresolved") and basis == state, "Unexplained outcome")


def check_recovery(proof, launch, rows):
    # interruption.json is exactly this serialized mapping, without the trailing LF.
    # Pin every field, including the recovered log hash and partial attempt metadata.
    check(digest(dumps(proof).removesuffix(b"\n")) == PINS["interruption"]
          and commit(launch) == PINS["interrupted_launch_projection"]
          and commit(rows[:37]) == PINS["retained_row_projection"],
          "Changed interruption record, original launch or retained capture")
    check(launch["receipt_sha256"] == proof["segment_sha256"] and launch["complete"] is False
          and launch["rc"] == 1073807364 and launch["log_rc"] == 1
          and launch["max"] == launch["seed113"] == launch["other"] == 0
          and proof["graded"] == list(range(1, 38))
          and set(launch["task_receipts"]) == {f"{i:02}" for i in proof["graded"]},
          "Unexpected interrupted launch")
    partial = proof["interrupted"]
    check([a["index"] for a in partial] == [38, 39] and all(a["saved_patch"] is False for a in partial)
          and sum(a["responses"] for a in partial) == proof["ungraded_agent_calls"]
          and sum(a["output_tokens"] for a in partial) == proof["ungraded_output_tokens"]
          and proof["graded_agent_calls"] + proof["ungraded_agent_calls"] == proof["engine_max"]
          == proof["engine_seed113"] and proof["engine_other"] == 0, "Inconsistent recovered calls")


def validate(run, rows):
    keys(run, "format mode scope plan settings pins_sha256 audit_sha256 launches recovery")
    check(run["format"] == FORMAT and run["mode"] in ("partial", "audited")
          and run["scope"] == SCOPE and commit(run["plan"]) == commit(PLAN)
          and commit(run["settings"]) == commit(SETTINGS) and run["pins_sha256"] == PINS, "Wrong run metadata")
    keys(run["audit_sha256"], "review exporter")
    hashes(*run["audit_sha256"].values())
    check(run["audit_sha256"]["review"] == PINS["review"], "Unexpected review code")
    audited = run["mode"] == "audited"
    check([x["index"] for x in rows] == list(IDS) and len(rows) == N, "Wrong task order")
    check(commit([{k: r[k] for k in COHORT} for r in rows]) == PINS["medium_projection"]
          and digest(("\n".join(r["task"] for r in rows) + "\n").encode()) == PINS["official_ids"],
          "Task list, inputs or prior evidence changed")
    check(commit([r["controls"]["receipt_sha256"] for r in rows]) == PINS["raw_control_receipts"]
          and commit([r["controls"] for r in rows]) == PINS["control_projection"], "Control receipts differ")
    for row in rows:
        try:
            check_row(row, audited)
        except (ValueError, KeyError, TypeError) as exc:
            raise ValueError(f"Check task {row['index']:02}") from exc
    agents = [r["attempt"] for r in rows if r["attempt"]]
    launches = run["launches"]
    check(type(launches) is list and (len(launches) == 2 or
          (not audited and len(launches) == 1 and len(agents) == 37)), "Unexpected launch count")
    proof = run["recovery"]
    check_recovery(proof, launches[0], rows)
    all_starts = agents + proof["interrupted"]
    for k in ("receipt_sha256", "capture_sha256", "attempt_id_sha256", "usage_sha256"):
        attempts = all_starts if k in ("attempt_id_sha256", "usage_sha256") else agents
        check(len({a[k] for a in attempts}) == len(attempts), "Duplicate attempt metadata")
    check(len({seg["receipt_sha256"] for seg in launches}) == len(launches), "Duplicate launch receipt")
    covered, images = set(), set()
    for index, launch in enumerate(launches):
        keys(launch, "receipt_sha256 image_sha256 elapsed_ms complete rc log_rc max seed113 other task_receipts")
        hashes(launch["receipt_sha256"], launch["image_sha256"])
        images.add(launch["image_sha256"])
        check(type(launch["complete"]) is bool and type(launch["task_receipts"]) is dict,
              "Malformed engine receipt")
        if launch["elapsed_ms"] is None:
            check(not audited and not launch["complete"] and launch["task_receipts"] == {}
                  and all(launch[k] is None for k in ("rc", "log_rc", "max", "seed113", "other")),
                  "Inconsistent open engine receipt")
            continue
        counts(*(launch[k] for k in ("elapsed_ms", "max", "seed113", "other")))
        check(all(type(launch[k]) is int and -2**31 <= launch[k] <= 2**31 for k in ("rc", "log_rc")),
              "Unexpected launch status")
        requests = responses = 0
        for key, receipt in launch["task_receipts"].items():
            check(key in {f"{i:02}" for i in IDS} and key not in covered, "Repeated launch task")
            a = rows[int(key) - 1]["attempt"]
            check(a and receipt == a["receipt_sha256"], "Unbound launch task")
            covered.add(key)
            requests += a["requests"]
            responses += a["responses"]
        if index == 0:
            check(requests == responses == proof["graded_agent_calls"], "Recovered agent totals differ")
        else:
            check(launch["complete"] and len(covered) == N
                  and launch["rc"] == launch["log_rc"] == launch["other"] == 0
                  and requests == responses == launch["max"] == launch["seed113"] > 0, "Launch totals differ")
    check(len(images) == 1 and (not audited or len(covered) == N), "Incomplete launch coverage or mixed images")


def summarize(run, rows):
    validate(run, rows)
    audited = run["mode"] == "audited"
    finished = [r for r in rows if r["attempt"] is not None]
    def ids(test):
        return [r["index"] for r in finished if test(r)]
    def state(r):
        return r["decision"]["outcome"]
    def mark(r):
        return (r["staged"] or r)["fresh"]
    totals = Counter(map(state, rows))
    counts_by_status = Counter(r["attempt"]["status"] for r in finished)
    launches = run["launches"]
    gaps = ids(lambda r: r["live"]["reward"] != r["fresh"]["reward"])
    parity = not gaps and all(r[k]["reward"] in (0, 1) for r in rows for k in ("live", "fresh")) if audited else None
    wall = sum(x["elapsed_ms"] for x in launches) if audited else None
    proof = run["recovery"]
    interrupted = [a["index"] for a in proof["interrupted"]]
    attempt_totals = {k: sum(r["attempt"][k] for r in finished) for k in AGENT_COUNTS if k != "peak_input"}
    engine_counts = {k: proof["engine_" + k] + launches[1][k] if audited else None
                     for k in ("max", "seed113", "other")}
    return dict(mode=run["mode"], planned=N, attempted=len(finished), launch_wall_ms=wall,
                confirmed_solved_out_of_51=totals["solved"] if audited else None,
                first_start_solves_ungraded_as_zero=len(ids(lambda r: state(r) == "solved" and
                                                           r["index"] not in interrupted)) if audited else None,
                observed_starts=len(finished) + len(interrupted), partial_attempts=interrupted,
                partial_responses=proof["ungraded_agent_calls"], partial_tokens=proof["ungraded_output_tokens"],
                observed_engine_calls=engine_counts["max"],
                observed_output_tokens=attempt_totals["output_tokens"] + proof["ungraded_output_tokens"],
                outcomes={k: totals[k] for k in STATES},
                ids_by_outcome={k: [r["index"] for r in rows if state(r) == k] for k in STATES},
                attempts_by_status=dict(counts_by_status),
                attempt_totals=attempt_totals,
                peak_input=max((r["attempt"]["peak_input"] for r in finished), default=None),
                engine_counts=engine_counts,
                medium_solved=sum(r["medium"]["outcome"] == "solved" for r in rows),
                gained=ids(lambda r: state(r) == "solved" and r["medium"]["outcome"] == "failed"),
                lost=ids(lambda r: state(r) == "failed" and r["medium"]["outcome"] == "solved"),
                live_reward_1=ids(lambda r: r["live"]["reward"] == 1),
                fresh_reward_1=ids(lambda r: r["fresh"]["reward"] == 1),
                original_reward_parity=parity, original_reward_gaps=gaps,
                staged=ids(lambda r: r["staged"] is not None),
                staged_recoveries=ids(lambda r: state(r) == "solved" and r["fresh"]["reward"] != 1),
                staged_reward_changes=ids(lambda r: r["staged"] and mark(r)["reward"] != r["fresh"]["reward"]),
                controls_by_review=dict(Counter(r["decision"]["control"] for r in rows)))


def unique(pairs):
    result = dict(pairs)
    check(len(result) == len(pairs), "Duplicate JSON key")
    return result


def dumps(x):
    return (json.dumps(x, ensure_ascii=True, indent=2, allow_nan=False) + "\n").encode()


FILES = ["verify.py", "run.json", "summary.json"] + [f"tasks/{i:02}.json" for i in IDS]


def manifest(blobs):
    check(set(blobs) == set(FILES), "Missing or unexpected file")
    return "".join(f"{digest(blobs[k])}  {k}\n" for k in sorted(blobs)).encode()


def verify(folder, allow_partial=False, medium=None):
    folder = Path(folder)
    check(not folder.is_symlink() and (folder / "tasks").is_dir() and not (folder / "tasks").is_symlink(),
          "Use a regular bundle directory")
    check({f.name for f in folder.iterdir()} == {"tasks", "verify.py", "run.json", "summary.json", "SHA256SUMS"}
          and {f.name for f in (folder / "tasks").iterdir()} == {f"{i:02}.json" for i in IDS},
          "Expected only the evidence files in this directory")
    def blob(name):
        p = folder / name
        check(not p.is_symlink() and p.is_file() and p.stat().st_size <= 1024**2, "Unexpected file type or size")
        return p.read_bytes()
    blobs = {k: blob(k) for k in FILES}
    checksums = blob("SHA256SUMS")
    check(manifest(blobs) == checksums, "SHA256SUMS mismatch")
    check(blobs["verify.py"] == Path(__file__).read_bytes(), "Verifier differs from the bundled version")
    def read(name):
        obj = json.loads(blobs[name], object_pairs_hook=unique)
        check(dumps(obj) == blobs[name], "Noncanonical or modified JSON")
        return obj
    run = read("run.json")
    rows = [read(f"tasks/{i:02}.json") for i in IDS]
    summary = summarize(run, rows)
    check(commit(read("summary.json")) == commit(summary), "Summary differs from task records")
    check(allow_partial or run["mode"] == "audited", "Provisional bundle. Use --allow-partial for inspection only.")
    if medium:
        medium_file(medium)
    return summary, digest(checksums)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", nargs="?", type=Path, default=Path(__file__).resolve().parent)
    parser.add_argument("--allow-partial", action="store_true")
    parser.add_argument("--medium-csv", type=Path, help="Optional exact prior public CSV")
    args = parser.parse_args()
    try:
        summary, root = verify(args.folder, args.allow_partial, args.medium_csv)
    except (ValueError, OSError, TypeError, KeyError, ArithmeticError, RecursionError):
        sys.exit("Evidence check failed. Verify the file set, hashes, row consistency and partial-run flag.")
    print(summary["mode"], "graded records", summary["attempted"], "of", N, "outcomes", summary["outcomes"])
    print("Interrupted starts", summary["partial_attempts"], "ungraded responses", summary["partial_responses"],
          "ungraded tokens", summary["partial_tokens"])
    print("SHA256SUMS digest", root)
    print(SCOPE)
