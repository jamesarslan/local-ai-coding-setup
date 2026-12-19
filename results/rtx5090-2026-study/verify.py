"""Verify the public RTX 5090 2026 Local Agent Study aggregates offline with Python 3.11+."""
import csv
import subprocess
import sys
import hashlib
import json
from math import comb, isclose
from pathlib import Path

HERE = Path(__file__).resolve().parent


def require(ok, label):
    if not ok:
        raise ValueError(f"Check failed for {label}")


def check_files():
    files = [p for p in HERE.rglob("*") if p.is_file() and p.name != "SHA256SUMS"]
    actual = [f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.relative_to(HERE).as_posix()}" for p in files]
    listed = (HERE / "SHA256SUMS").read_text(encoding="utf-8").splitlines()
    require(len(files) == 15 and sorted(actual) == sorted(listed), "SHA256SUMS and package contents")


def check_pair(row):
    pair = row["vs_stock"]
    n, ref, cand = row["n"], row["stock"], row["cand"]
    w, l = pair["wins"], pair["losses"]
    label = row["id"]
    both, neither = cand - w, n - ref - w
    require(all(type(k) is int and k >= 0 for k in (w, l, both, neither)), label)
    require(n > 0 and both + l == ref, label)
    require((pair["n"], pair["ref"], pair["cand"]) == (n, ref, cand), label)
    for field, count in (("cand_pct", cand), ("ref_pct", ref), ("delta_pp", w - l)):
        require(pair[field] == round(100 * count / n, 2), f"{label} {field}")
    low = -100 if l else 0
    high = 100 if w else 0
    require(low <= pair["ci_lo_pp"] <= pair["delta_pp"] <= pair["ci_hi_pp"] <= high, f"{label} CI bounds")
    exact = min(1.0, 2 * sum(comb(w + l, k) for k in range(min(w, l) + 1)) / 2**(w + l))
    require(isclose(exact, pair["p_exact"], rel_tol=1e-10), f"{label} exact p")
    return exact


def check_holm(rows):
    ordered = sorted((check_pair(row), row["id"], row["vs_stock"]) for row in rows)
    adjusted = 0.0
    for i, (p, key, pair) in enumerate(ordered):
        adjusted = max(adjusted, min(1.0, p * (len(rows) - i)))
        require(isclose(adjusted, pair["p_holm"], rel_tol=1e-10), f"{key} Holm p")


def check_csv(rows):
    with (HERE / "paired.csv").open(encoding="utf-8", newline="") as stream:
        for record, row in zip(csv.DictReader(stream), rows, strict=True):
            p = row["vs_stock"]
            require(record["suite"] == row["id"], row["id"])
            require(int(record["n"]) == row["n"] and int(record["stock"]) == row["stock"] and int(record["cand"]) == row["cand"], row["id"])
            require(int(record["wins"]) == p["wins"] and int(record["losses"]) == p["losses"], row["id"])
            require(float(record["delta_vs_stock_pp"]) == p["delta_pp"], row["id"])
            require(float(record["p_exact"]) == float(f"{p['p_exact']:.4g}"), row["id"])
            require(float(record["p_holm"]) == float(f"{p['p_holm']:.4g}"), row["id"])


def main():
    check_files()
    subprocess.run([sys.executable, "-I", "-B", str(HERE / "verify-items.py")], check=True)
    study = json.loads((HERE / "results.json").read_bytes())
    rows = study["paired_muse"]
    require(len(rows) == len({r["id"] for r in rows}) == 12, "12 unique paired Muse v4 measures")
    check_holm(rows)
    check_csv(rows)
    require(len(study["leaderboard_high"]) == 6, "6 models in high leaderboard")
    require(study["leaderboard_high"][0]["passed"] == 411, "Muse v4 Champion 411/488")
    require(len(study["muse_v3_multiseed_low"]["seeds"]) == 3, "3 independent multi-seed runs")
    print("RTX 5090 2026 Study | 15 hashes, 12 paired Muse v4 comparisons, 3 seeds, and 6-model high leaderboard verified")


if __name__ == "__main__":
    main()
