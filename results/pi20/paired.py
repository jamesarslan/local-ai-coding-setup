"""Reproduce the paired Pi comparison from the published CSV. Requires NumPy."""
from pathlib import Path
import csv
import json
import sys

import numpy as np

SEEDS = (113, 227, 349)
VARIANTS = ("Original", "HarnessHub", "Fusion")


def evaluate(rows):
    task_ids = sorted({row['task'] for row in rows})
    table = {(r['variant'], int(r['seed']), r['task']): r for r in rows}
    expected = {(v, s, t) for v in VARIANTS for s in SEEDS for t in task_ids}
    if len(task_ids) != 20 or len(rows) != len(expected) or set(table) != expected:
        raise ValueError("Expected 20 distinct IDs and nine attempts per ID")
    for r in rows:
        if int(r["timed_out"]) not in (0, 1) or int(r["clean"]) != int(
                not any(int(r[k]) for k in ("timed_out","pi_rc","visible_rc","hidden_rc"))):
            raise ValueError("Inconsistent grading")
    def array(v, k):
        return np.array([[float(table[v, s, t][k]) for s in SEEDS] for t in task_ids])
    # One row per task. Keep paired variants and all of a task's seeds together.
    sample = np.random.default_rng(20261212).integers(0, 20, size=(50000, 20))
    def interval(x):
        return [round(float(i), 3) for i in np.percentile(x, [2.5, 97.5])]
    def compare(other):
        x, y = (array(v, 'clean') for v in ("Fusion", other))
        shared = x * y
        if not (shared.sum(axis=0) > 0).all():
            raise ValueError("No common successes in at least one seed")
        delta = (x - y)
        quality = interval(delta.mean(axis=1)[sample].mean(axis=1) * 100)
        def summarize(metric):
            a, b = [array(v, metric) * shared for v in ("Fusion", other)]
            by_task_a, by_task_b = a.sum(axis=1), b.sum(axis=1)
            sample_a = by_task_a[sample].sum(axis=1)
            sample_b = by_task_b[sample].sum(axis=1)
            use = sample_b > 0
            leave = b.sum() - by_task_b
            return dict(fusion=round(float(a.sum()), 2), control=round(float(b.sum()), 2),
                        saving_pct=round(float((1 - a.sum()/b.sum()) * 100), 3),
                        per_seed_pct=np.round((1 - a.sum(axis=0)/b.sum(axis=0)) * 100, 3).tolist(),
                        interval_pct=interval((1 - sample_a[use]/sample_b[use]) * 100),
                        leave_one_task_out_pct=np.round((1 - (a.sum()-by_task_a)/leave)*100, 3).tolist())
        tokens = summarize('output_tokens')
        timeouts = [int(array(v, "timed_out").sum()) for v in ("Fusion", other)]
        quality_pass = quality[0] > 0 and bool((delta.sum(axis=0) > 0).all())
        cost_pass = (tokens['saving_pct'] >= 10 and tokens['interval_pct'][0] > 0
                     and min(tokens['per_seed_pct']) > 0 and delta.sum() >= 0 and timeouts[0] <= timeouts[1])
        return dict(control=other, fusion_clean=int(x.sum()), control_clean=int(y.sum()),
                    clean_difference_pp=round(float(delta.mean()*100), 3), clean_interval_pp=quality,
                    per_seed_net_solves=delta.sum(axis=0).astype(int).tolist(),
                    won=int((delta > 0).sum()), lost=int((delta < 0).sum()), paired_successes=int(shared.sum()),
                    fusion_timeouts=timeouts[0], control_timeouts=timeouts[1], matched_tokens=tokens,
                    matched_seconds=summarize('seconds'), matched_tools=summarize('tools'),
                    quality_signal=bool(quality_pass), cost_signal=bool(cost_pass))
    return dict(seeds=SEEDS, task_order=task_ids, resamples=50000, rng_seed=20261212,
                comparisons=[compare('Original'), compare('HarnessHub')])


if __name__ == "__main__":
    source = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).with_name("pi.csv")
    with source.open(encoding="utf-8", newline="") as stream:
        result = evaluate(list(csv.DictReader(stream)))
    print(json.dumps(result, indent=2, allow_nan=False))
