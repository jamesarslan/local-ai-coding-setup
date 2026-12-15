"""Verify the public Qwen4 Pi-Agent v5.0 aggregates offline with Python 3.11+."""
import csv
import hashlib
import json
from math import comb, isclose
from pathlib import Path

HERE = Path(__file__).resolve().parent


def require(ok, label):
    if not ok:
        raise ValueError(f"Check failed for {label}")


def check_files():
    files = [p for p in HERE.iterdir() if p.is_file() and p.name != "SHA256SUMS"]
    actual = [f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.name}" for p in files]
    listed = (HERE / "SHA256SUMS").read_text(encoding="utf-8").splitlines()
    # Path ordering varies between Windows and POSIX. Check every name and digest independent of order.
    require(len(files) == 6 and sorted(actual) == sorted(listed), "SHA256SUMS and package contents")


def check_pair(row, ref):
    """Recover the 2x2 table and compute the two-sided exact McNemar p-value."""
    pair = row["vs_" + ref]
    n, base, v5 = row["n"], row[ref], row["v5"]
    w, l = pair["wins"], pair["losses"]
    label = f"{row['id']} vs {ref}"
    both, neither = v5 - w, n - base - w
    require(all(type(k) is int and k >= 0 for k in (w, l, both, neither)), label)
    require(n > 0 and both + l == base, label)
    require((pair["n"], pair["ref"], pair["cand"]) == (n, base, v5), label)
    for field, count in (("cand_pct", v5), ("ref_pct", base), ("delta_pp", w - l)):
        require(pair[field] == round(100 * count / n, 2), f"{label} {field}")
    # A resampled case contributes +1, 0 or -1. Only observed outcomes are possible.
    low = -100 if l else 0
    high = 100 if w else 0
    require(low <= pair["ci_lo_pp"] <= pair["delta_pp"] <= pair["ci_hi_pp"] <= high,
            f"{label} interval bounds")
    exact = min(1.0, 2 * sum(comb(w + l, k) for k in range(min(w, l) + 1)) / 2**(w + l))
    require(isclose(exact, pair["p_exact"], rel_tol=1e-10), f"{label} exact p")
    return exact


def check_holm(rows, ref):
    ordered = sorted((check_pair(row, ref), row["id"], row["vs_" + ref]) for row in rows)
    adjusted = 0.0
    for i, (p, key, pair) in enumerate(ordered):
        adjusted = max(adjusted, min(1.0, p * (len(rows) - i)))
        require(isclose(adjusted, pair["p_holm"], rel_tol=1e-10), f"{key} Holm p vs {ref}")


def check_csv(rows):
    with (HERE / "paired.csv").open(encoding="utf-8", newline="") as stream:
        for record, row in zip(csv.DictReader(stream), rows, strict=True):
            key = row["id"]
            expected = {field: row[field] for field in ("n", "stock", "v4", "v5")}
            expected["v5_pct"] = row["vs_stock"]["cand_pct"]
            expected["p_holm_stock"] = row["vs_stock"]["p_holm"]
            for ref in ("stock", "v4"):
                pair = row["vs_" + ref]
                expected[f"delta_vs_{ref}_pp"] = pair["delta_pp"]
                expected[f"ci_{ref}_lo"] = pair["ci_lo_pp"]
                expected[f"ci_{ref}_hi"] = pair["ci_hi_pp"]
                expected[f"p_exact_{ref}"] = pair["p_exact"]
            require(record.pop("suite") == key and record.keys() == expected.keys(), f"{key} CSV")
            for name, value in expected.items():
                target = float(f"{value:.4g}") if name.startswith("p_") else value
                require(float(record[name]) == target, f"{key} CSV {name}")


def main():
    check_files()
    study = json.loads((HERE / "results.json").read_bytes())
    rows = study["suites"]
    require(len(rows) == len({row["id"] for row in rows}) == 16, "16 unique paired measures")
    for ref, count in (("stock", 7), ("v4", 0)):
        check_holm(rows, ref)
        require(sum(r["vs_" + ref]["p_holm"] < .05 for r in rows) == count, f"Holm count vs {ref}")
    check_csv(rows)
    for suite, change in (("bfcl_pi", -46.1), ("polyglot", -39.3), ("pi20", 19.8), ("swe20", 29.6)):
        times = study["efficiency"][suite + "_sec"]
        require(round(100 * (times["v5"] / times["v4"] - 1), 1) == change, f"{suite} time")
    speed = study["speed"]
    for draft, gain in (("mtp3", 25.5), ("mtp5", 3.8)):
        ratio = speed["v5_mtp5"]["decode_tps"] / speed["v4_" + draft]["decode_tps"]
        require(round(100 * (ratio - 1), 1) == gain, f"decode gain vs v4 {draft}")
    print("Qwen4 Pi-Agent v5.0 | 6 hashes, 16 CSV rows and 32 paired comparisons verified")


if __name__ == "__main__":
    main()
