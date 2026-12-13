# Inkling on one RTX 5090

James Arslan · 12–13 December 2026 · Independent SWE-bench Pro V2 HARD-51 evaluation

**40/51 solved (78.43%)** with Inkling-2-Mini-Derisked, DUNNO 1.0.2 Minimal, maximum reasoning and mini-SWE-agent 2.4.6. I graded one captured patch for each of the 51 official task IDs. Windows Update interrupted two additional starts before patch capture. Counting those interruptions as failures on the first start gives **40/51**.

[Open the task report](report.html) · [Task results](tasks.csv) · [Special grading cases](checks.csv) · [Frozen plan](PROTOCOL.md) · [Evidence summary](evidence/summary.json)

![Local and published results](01-comparison.png)

## How the runs compare

| Run | Solved | Rate | Source |
| --- | ---: | ---: | --- |
| RTX 5090 · Derisked · max · DUNNO 1.0.2 | 40/51 | 78.43% | [This run](tasks.csv) |
| RTX 5090 · Harness Hub · medium · DUNNO 1.0.0 | 34/51 | 66.67% | [Earlier run](https://github.com/jamesarslan/local-ai-coding-setup/tree/8ee7b95beb3d715d6f5a9ed08c645a6895465d08/results/hard51) |
| Claude Sonnet 5.5 · xhigh | 36/51 equivalent | 70.59% | [Scale HARD leaderboard](https://labs.scale.com/leaderboard/swe_bench_pro_public_v2?tab=hard) |
| Derisked · max · RTX PRO 6000 · Config A | 39/51 | 76.47% | [DUNNO author](https://github.com/lotar/dunno-engine/blob/7865a7d5a0988df875aa66b057668babf30d4101/BENCHMARKS.md#4-swe-bench-pro-v2-hard-51-authoritative-fresh-sandbox-patchreplayagent) |

My result is 4 tasks above Sonnet's published equivalent and 1 task above DUNNO's published RTX PRO 6000 result. I ran both RTX 5090 rows. The other rows are external references. The Sonnet figure is the percentage displayed on the HARD tab for mini-SWE-agent, converted to its 51-task equivalent. The DUNNO author used a 96 GB RTX PRO 6000 and a different KV profile. These are point estimates with different inference and execution budgets. No general model ranking follows from one run.

For comparison on the same GPU model, the [author's benchmark notes](https://github.com/lotar/dunno-engine/blob/7865a7d5a0988df875aa66b057668babf30d4101/BENCHMARKS.md#4-swe-bench-pro-v2-hard-51-authoritative-fresh-sandbox-patchreplayagent) also give **36/51 and 37/51** for two earlier RTX 5090 configurations. Those used different builds. The notes report a 60-second command limit for the Sonnet reference. This run allowed 300 seconds per shell command.

### Which tasks changed?

- Both local setups solved 33 of the same tasks. The net change was +6 out of 51.
- Newly solved compared with the earlier local run — 01, 07, 23, 33, 34, 37, 46.
- Previously solved tasks that failed this time — 36.
- Unresolved and given zero credit — 28.

The earlier local run used the Harness Hub checkpoint and a 60-second command limit. The new one used Derisked, the updated prompt and harness behavior, a 300-second limit and different inference settings. These changes prevent attributing the result solely to reasoning effort, the checkpoint or the engine. A separate earlier experiment retried failures. Its patches and scores never enter this run.

![Changes between two complete local task sets](02-task-changes.png)

## What ran

One RTX 5090 with DFlash2, no extra adapter, and DUNNO 1.0.2 at commit `7865a7d5a0988df875aa66b057668babf30d4101`. I used the [RTX 5090 B_ring preset](https://github.com/lotar/dunno-engine/tree/7865a7d5a0988df875aa66b057668babf30d4101/rtx5090) with 28 GiB of host KV on this machine. Full-attention KV was FP8 and the sliding rings used BF16. The proxy ran in Minimal mode with structured compaction at 210,000 tokens. Context was 262,144 tokens. Maximum output was 65,536 tokens per request. Temperature and top-p were 1, top-k was 0, and seed was 113.

I used the [official 51 IDs](https://github.com/scaleapi/SWE-bench_Pro-os/blob/66f92766bba642462d4bbe5479e83f91f9211862/v2/hard51_ids.txt), pinned images and original task instructions. Two independent mini-SWE-agent processes shared the GPU. Each had one CPU and 4 GiB in a Docker container with no network, no host mounts, no model credentials and no verifier tests. Commands could run for 300 seconds. Agents had a soft limit at 49 minutes and a hard limit at 50 minutes.

This is a local integration. I used DockerEnvironment and direct local HTTP with the [release template](https://github.com/lotar/dunno-engine/blob/7865a7d5a0988df875aa66b057668babf30d4101/swebench/mini_local.yaml) and the pipeline, stall and patch-capture helpers from the DUNNO host patch. I did not submit the result to Scale or certify it through Harbor.

## Audit

**37 original fresh passes** plus **3 additional passes** after staging offline dependencies gave the final count. Every pass required all designated tests, a working reference patch and a rejected empty control. Rechecks always used the same saved patch. The original live and first fresh rewards differed on task 22. All first grades remain in the evidence.

The same three tasks, 22, 24, 51, passed after restoring dependencies in both local runs. The difference between the two runs stays at six solves using either scoring method.

| Grading method | Earlier medium | New max |
| --- | ---: | ---: |
| First fresh replay | 31/51 | 37/51 |
| After dependency checks | 34/51 | 40/51 |

With the staged dependencies, the unchanged patches passed all 80 required checks on task 22, all 6 on task 24 and all 10 on task 51. The Tutanota task (51) initially stopped during the offline npm build. Once the dependencies were present, the reference passed 10/10 and the empty control passed only 2/10.

Nine dependency checks used frozen resources from the earlier work. Task 17 replaced a dependency with an incomplete local module. Task 18 required an extra diagnostic with five authenticated AWS module versions. The reference then passed all six checks and the generated patch still failed compilation. Neither received credit. The machine-readable first recheck remains intact. Task 28 requested a network-only Go version list during the empty control, so it remains unresolved with zero credit. Tasks 18 and 28 correspond to the two offline dependency cases the DUNNO author identifies in the alternative 49-task denominator. I kept all 51 in every score.

[Special grading cases](checks.csv) lists every staged replay, non-test grade and special empty-control review. Some empty patches fail to compile or their results cannot be parsed. Where relevant, I checked these rejections against earlier reviewed results, including the underlying test outcomes if timing or ordering differed. A zero in a required-test count can mean the build failed before tests ran. [The full table](tasks.csv) records both how many required tests appeared and how many passed.

### Restart and compute

Windows Update stopped the first session at 03:59 Stockholm time on 13 December. Tasks 01–37 were already graded. I preserved their receipt hashes and archived the incomplete starts of tasks 38 and 39. Neither had a patch or grade to select from. I resumed at 38 with the same image, settings, runner, template and seed. Tasks 40–51 had not previously started.

The first launcher could not finish its Docker log query during shutdown. Its original nonzero return code and zero counters remain in [run.json](evidence/run.json). I recovered 3,334 max-effort, seed-113 calls from the stopped engine. Of these, 3,279 belong to the first 37 completed tasks, and 55 belong to the interrupted starts. The partial attempts used 44,231 output tokens. They count toward compute, never toward solves.

- Active benchmark time across both sessions — **5h 46m 59s**, including original grading and excluding the restart gap, setup and later rechecks.
- Output tokens from graded attempts — **3,467,629**, versus 1,990,743 in the earlier run (+74.2%).
- Summed agent time for graded attempts — **11h 00m 12s**, versus 6h 53m 29s in the earlier run (+59.7%). Concurrent agents overlap, so this total exceeds wall time.
- Recorded output tokens including interrupted work — **3,511,860** across 4,853 engine calls.
- Recorded agent exits for the 51 patches — Submitted (51).

## Verify the records

Extract the archive. From the extracted directory, run the following command using Python 3.11 or later. It uses only the standard library and makes no network requests.

```sh
python -I -B evidence/verify.py
```

The verifier checks the 51 task identities, prior results, patch and evidence commitments, required-test counts, controls, staging decisions, interruption evidence, engine counters and recomputed summary. To compare the original medium CSV byte for byte, add `--medium-csv path/to/tasks.csv` using [the prior CSV](https://github.com/jamesarslan/local-ai-coding-setup/blob/8ee7b95beb3d715d6f5a9ed08c645a6895465d08/results/hard51/evidence/tasks.csv).

Evidence manifest SHA-256 — `61122add193319158739964a2a9892ca106ec554d9113ec49832160b3c621499`.

These records allow an internal consistency check. Hashes alone cannot prove that a particular GPU ran inference or independently execute a patch. Raw prompts, model-generated diffs, full logs, credentials, test bodies and model files are excluded. The frozen protocol records the original plan. The restart disclosure above explains the deviation.

## Two fixes sent upstream

- [GNU patch compatibility](https://github.com/lotar/dunno-engine/pull/7) addresses [issue #6](https://github.com/lotar/dunno-engine/issues/6). The upstream SWE-bench suite went from 16 passing tests and five setup failures to 21 passing tests. The generated Python was byte-identical to the original Git-applied file. All 139 proxy tests passed separately.
- [CUDA patch 0068](https://github.com/lotar/dunno-engine/pull/9) addresses [issue #8](https://github.com/lotar/dunno-engine/issues/8). The pinned 81-patch series applied cleanly and matched the series used to build this image. These fixes address installation and testing. Neither establishes a model-quality gain.
