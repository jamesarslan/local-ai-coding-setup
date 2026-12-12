# Fusion release test, 12 December 2026

This plan was written before the first full seeded run. The earlier unseeded trials motivated this comparison. The same 20 local fixture repositories were used during adapter selection, so this is a replication on familiar tasks. It is neither SWE-bench nor Terminal-Bench. Model training used seed 42. The seeds below control inference.

| Seed | First | Second | Third |
|---|---|---|---|
| 113 | HarnessHub | Original | Fusion |
| 227 | Original | Fusion | HarnessHub |
| 349 | Fusion | HarnessHub | Original |

Use the same DUNNO Minimal server settings, default temperature 1, Pi 1.8.0, four default coding tools, no unrelated extensions or user profiles, a fixed seed on each model request in each run, medium reasoning, and unchanged prompts, budgets and tests. Log the Pi hook and engine seed counts. GPU scheduling, time-dependent prompts, paths and tool results can vary. Count every attempt. Record technical failures separately from model failures. Retain all timeouts, including passing patches.

The primary comparison is Fusion versus the unmodified original. The community Harness Hub adapter is a separate practical control. The primary outcome is the count of tasks with successful Pi exit, no timeout and both visible and hidden tests passing. Summarize total attempts and each seed. The practical cost outcome is generated tokens over paired clean successes. Report elapsed time and tool errors separately. Also show total costs including failed runs, with partial token warnings. Resample whole task IDs with replacement, keeping all three seeds and model pairs together, for descriptive 95% percentile intervals. The 60 observations per model are repeated measurements on 20 tasks.

For a public gain claim require either a positive paired solve difference with a lower 95% bound above zero, or at least 10% lower matched token use with a 95% interval excluding zero savings and no drop in aggregate clean solves or increase in timeouts. The claimed direction must hold across all three seeds. Apply the same standard separately to claims against the community control. A result on this suite alone cannot establish general or commercial superiority. If the stock comparison falls short, keep the adapter private and draft a factual report. Do not rank local results against published scores from other suites.
