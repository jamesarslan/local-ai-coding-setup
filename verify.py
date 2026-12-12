"""Verify the published records offline with Python 3.11+ and its standard library."""
from collections import Counter
import csv
from decimal import Decimal
import hashlib
from itertools import product
import json
from pathlib import Path
import re
import runpy
import subprocess
import sys
import tempfile
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parent
PI = ROOT / "results/pi20"
HARD = ROOT / "results/hard51"
SEEDS = (113, 227, 349)
# Clean, timeouts, output tokens, elapsed seconds, calls, tool errors
TOTALS = {
    "Original": (58, 2, 377510, "1782.40", 404, 27),
    "Fusion": (57, 3, 323303, "1926.20", 406, 20),
    "HarnessHub": (60, 0, 281611, "1211.14", 404, 22),
}


def require(ok, label):
    if not ok:
        raise ValueError(f"Check failed for {label}")


def read(path):
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def manifest(base):
    entries = (base / "SHA256SUMS").read_text(encoding="utf-8").splitlines()
    seen = set()
    for entry in entries:
        digest, name = entry.split("  ", 1)
        file = base / name
        require(file.resolve().is_relative_to(base) and name not in seen, name)
        require(hashlib.sha256(file.read_bytes()).hexdigest() == digest, name)
        seen.add(name)
    files = {f.relative_to(base).as_posix() for f in base.rglob("*")
             if f.is_file() and f.suffix in {".csv", ".json", ".png", ".py", ".md"}}
    require(files == seen, f"{base.name} manifest coverage {files ^ seen}")
    print(f"{base.name} | {len(seen)} file hashes verified", flush=True)


def total(rows, field):
    return sum(int(r[field]) for r in rows)


def seconds(rows):
    return sum(Decimal(r["seconds"]) for r in rows)


def attempts(rows, key, expected):
    indexed = {}
    for r in rows:
        k = (r[key], int(r["seed"]), r["task"])
        require(k not in indexed, f"duplicate {k}")
        passed = not any(int(r[f]) for f in ("visible_rc", "hidden_rc", "pi_rc", "timed_out"))
        require(int(r["clean"]) == passed and r["timed_out"] in {"0", "1"}, k)
        indexed[k] = r
    require(set(indexed) == expected, f"attempts by {key}")
    return indexed


def pi20():
    rows = read(PI / "pi.csv")
    paired = json.loads((PI / "paired.json").read_bytes())
    tasks = paired["task_order"]
    require(len(set(tasks)) == len(tasks) == 20 and tuple(paired["seeds"]) == SEEDS, "Pi20 IDs")
    table = attempts(rows, "variant", set(product(TOTALS, SEEDS, tasks)))
    runs = json.loads((PI / "summaries.json").read_bytes())
    require(len(runs) == 9 and {(r["variant"], r["seed"]) for r in runs} ==
            set(product(TOTALS, SEEDS)), "nine Pi20 runs")
    merged = runpy.run_path(str(ROOT / "recipe/checkpoint.py"))["MERGED"]
    for run in runs:
        v, seed = run["variant"], run["seed"]
        group = [table[v, seed, t] for t in tasks]
        for field in ("clean", "tools", "tool_errors", "output_tokens", "requests"):
            require(total(group, field) == run[field], (v, seed, field))
        require(total(group, "timed_out") == run["timeouts"] and
                seconds(group) == Decimal(str(run["seconds"])) and
                run["requests"] == run["recorded_by_engine"], (v, seed))
        if v == "HarnessHub":
            require(run["weights_sha256"] == merged, "selected model hash")
    for v, expected in TOTALS.items():
        group = [r for r in rows if r["variant"] == v]
        actual = (total(group, "clean"), total(group, "timed_out"), total(group, "output_tokens"),
                  f"{seconds(group):.2f}", total(group, "tools"), total(group, "tool_errors"))
        require(actual == expected, f"{v} totals {actual}")
        print(f"Pi20 | {v} {actual[0]}/60 clean, {actual[1]} timeouts, {actual[3]} s", flush=True)

    daily = read(PI / "daily.csv")
    servers = ("dunno100", "sglang")
    pairs = attempts(daily, "server", set(product(servers, SEEDS, tasks)))
    require(all(r["variant"] == "HarnessHub" and r["weights_sha256"] == merged for r in daily),
            "same daily weights")
    for s, t in product(SEEDS, tasks):
        require(table["HarnessHub", s, t].items() <= pairs["dunno100", s, t].items(), (s, t))
    shared = [(s, t) for s, t in product(SEEDS, tasks)
              if all(int(pairs[v, s, t]["clean"]) for v in servers)]
    require(len(shared) == 58 and total(daily, "timed_out") == 2, "shared solves and timeouts")
    times = [seconds(pairs[v, s, t] for s, t in shared) for v in servers]
    require(times == [Decimal("1077.62"), Decimal("703.76")], "shared elapsed seconds")
    print("Deployment comparison | 58 matched clean pairs on identical weights", flush=True)


def hard51():
    evidence = HARD / "evidence/tasks.csv"
    subprocess.run([sys.executable, "-I", "-B", str(ROOT / "benchmark/prepare.py"),
                    "self-test", "--evidence", str(evidence)], check=True)
    rows = read(evidence)
    require(Counter(r["outcome"] for r in rows) == {"solved": 34, "failed": 16, "unresolved": 1},
            "HARD-51 outcomes")
    require(total(rows, "requests") == 3327, "model request count")
    require(sum(r["original_replay_reward"] == "1" for r in rows) == 31, "initial replay")
    require([int(r["index"]) for r in rows if r["outcome"] == "solved" and
             r["original_replay_reward"] != "1"] == [22, 24, 51], "dependency rechecks")
    scores = read(HARD / "scores.csv")
    require(len(scores) == 19 and sum(r["source"] == "Scale HARD" for r in scores) == 18,
            "leaderboard snapshot")
    for name, source, effort, count in (("Inkling-2-Mini", "Local RTX 5090", "medium", 34),
                                        ("Claude Sonnet 5.5", "Scale HARD", "xhigh", 36)):
        matches = [r for r in scores if r["model"] == name and r["source"] == source
                   and r["effort"] == effort and r["agent"] == "mini-swe-agent"]
        require(len(matches) == 1 and matches[0]["percent"] == f"{100 * count / 51:.2f}", name)


def profiles():
    client = runpy.run_path(str(ROOT / "clients/init.py"))
    with tempfile.TemporaryDirectory() as work:
        root = Path(work).resolve()
        files = client["build"](root / "unused-key")
        client["create"](root, files)
        config = json.loads((root / "omp/config.yml").read_bytes())
        roles = config["modelRoles"]
        require(len(roles) == 19 and set(roles.values()) == {client["SELECTOR"]}, "OMP roles")
        for f in ("pi/models.json", "omp/models.yml"):
            providers = json.loads((root / f).read_bytes())["providers"]
            require(list(providers) == [client["PROVIDER"]] and
                    providers[client["PROVIDER"]]["baseUrl"] == "http://127.0.0.1:8897/v1", f)
        try:
            client["create"](root, files)
        except ValueError:
            pass
        else:
            raise ValueError("Existing profiles must be preserved")
    print("Client profiles | Pi and 19 OMP roles point to loopback")


def links():
    count = 0
    docs = [ROOT / "README.md"]
    for folder in ("archive", "benchmark", "clients", "docs", "recipe", "results"):
        docs.extend((ROOT / folder).rglob("*.md"))
    for doc in docs:
        for name in re.findall(r"\[[^\]]*\]\(([^)]+)\)", doc.read_text(encoding="utf-8")):
            url = urlsplit(name)
            if url.scheme or not url.path:
                continue
            path = (doc.parent / unquote(url.path)).resolve()
            require(path.is_relative_to(ROOT) and path.exists(), f"{doc.name} -> {name}")
            count += 1
    print(f"Documentation | {count} local links resolve")


if __name__ == "__main__":
    manifest(PI)
    manifest(HARD)
    pi20()
    hard51()
    profiles()
    links()
    print("Offline checks passed. No model or task was run.")
