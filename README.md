# Local coding on one RTX 5090

**[Max recipe](benchmark/max-1.0.2/README.md) · [All 51 results](results/hard51-max/README.md) · [Daily server](recipe/README.md) · [Pi and OMP](clients/README.md) · [Research notes](docs/decisions.md) · [Archive](archive/README.md)**

**Inkling-2-Mini-Derisked solved 40 of 51 tasks (78.43%) on SWE-bench Pro V2 HARD-51** on my 32 GB RTX 5090. I used DUNNO 1.0.2 Minimal, maximum reasoning and mini-SWE-agent 2.4.6. I used the released Derisked weights without an additional adapter.

I graded one saved patch per task. **37 passed on the first fresh replay** and three more passed after restoring dependencies in offline grading containers. Ten failed. One unresolved case received zero credit. A Windows update interrupted two starts before patch capture. Neither restarted task passed.

![SWE-bench Pro V2 HARD-51. This RTX 5090 run solved 40, DUNNO’s published RTX PRO 6000 run solved 39, Scale lists Sonnet 5.5 at the equivalent of 36 and the earlier local run solved 34.](results/hard51-max/01-comparison.png)

[Task CSV](results/hard51-max/tasks.csv) · [Special grading cases](results/hard51-max/checks.csv) · [Run metadata](results/hard51-max/evidence/run.json) · [Frozen protocol](results/hard51-max/PROTOCOL.md) · [Offline report](results/hard51-max/report.html)

[Scale lists Claude Sonnet 5.5 at 70.59%](https://labs.scale.com/leaderboard/swe_bench_pro_public_v2?tab=hard), equivalent to 36/51. [DUNNO reports 39/51 on an RTX PRO 6000](https://github.com/lotar/dunno-engine/blob/v1.0.2/BENCHMARKS.md#4-swe-bench-pro-v2-hard-51-authoritative-fresh-sandbox-patchreplayagent). Both are published references. I ran the two RTX 5090 configurations independently with one seed per setup. My Max run allowed 300 seconds per shell command, compared with the reported 60 seconds for Sonnet. These figures describe different systems and budgets. This is a local evaluation outside the official leaderboard.

## What changed on the 5090

| Same 51 task IDs | Earlier medium | New Max |
| --- | ---: | ---: |
| Model | Inkling + Harness Hub Pi adapter | Inkling-2-Mini-Derisked |
| Engine | DUNNO 1.0.0 | DUNNO 1.0.2 |
| Output limit per request | 32,768 | 65,536 |
| Time per shell command | 60 s | 300 s |
| First fresh replay | 31/51 | **37/51** |
| After dependency checks | [34/51](results/hard51/README.md) | [**40/51**](results/hard51-max/README.md) |
| Output tokens for graded attempts | 1,990,743 | 3,467,629 |
| Active wall time including initial grading | 3h 33m 51s | 5h 46m 59s |

Both runs recovered the same three tasks, 22, 24 and 51, after restoring offline dependencies. The six-task gain held under both grading methods. Max used 74.2% more output tokens for graded attempts. The two interrupted starts consumed a further 44,231 tokens. The checkpoint, engine, prompt and budgets all changed, so the results cannot isolate the effect of reasoning effort.

![Both setups solved 33 tasks. Seven were new solves, one was lost, nine failed in both runs and one remained unresolved.](results/hard51-max/02-task-changes.png)

## Start here

| Goal | Start with | What you need |
| --- | --- | --- |
| Check the numbers | `python -I -B verify.py` | Python 3.11+, no GPU or network |
| Reproduce the 40/51 setup | [Derisked, DUNNO 1.0.2 and Max](benchmark/max-1.0.2/README.md) | Linux or WSL2, NVIDIA Docker support and space for the task images |
| Serve the daily model | [Pinned downloads, merge and Docker build](recipe/README.md) | Linux or WSL2, Python 3.12–3.14, NVIDIA Docker support, roughly 100 GB free |
| Code against the local endpoint | [Isolated client profiles](clients/README.md) | Pi 1.8.0 or Oh My Pi 19.4.9 |
| Run the 20 development tasks | [Pi20 Bench](https://github.com/jamesarslan/pi20-bench) | A disposable environment with the test toolchains |
| Reproduce the earlier 34/51 setup | [Medium runner and image lock](benchmark/README.md) | Linux Docker, Python 3.13, substantial temporary storage |

```bash
git clone https://github.com/jamesarslan/local-ai-coding-setup.git
cd local-ai-coding-setup
python -I -B verify.py
```

The offline check recomputes both results, checks all 51 task identities, image digests, frozen dependency manifests, launch settings and file hashes. It checks consistency of the published records. It cannot independently establish GPU execution. To explore the report locally, open [report.html](results/hard51-max/report.html) in a browser after cloning.

## What I use for everyday coding

For writing a function, explaining code or adding a small test, I start at **medium** in Pi or OMP. For a difficult bug that spans multiple files I would try the [Max setup](benchmark/max-1.0.2/README.md). My daily checkpoint finished all 60 Pi20 attempts across three seeds. HARD-51 used a different agent, so it leaves the value of Max for routine questions open.

| Component | Selected configuration |
| --- | --- |
| Weights | [Thinking Machines Inkling-2-Mini](https://huggingface.co/thinkingmachines/Inkling-2-Mini) with the [Harness Hub adapter](https://huggingface.co/harness-hub/Inkling-2-Mini-pi-adapted) merged once into 96 BF16 attention matrices |
| Speculation | [Inco DFlash2](https://huggingface.co/incoai/Inkling-2-Mini-DFlash2) as a separate draft model |
| Serving | [DUNNO Engine 1.0.0](https://github.com/lotar/dunno-engine/tree/dab1208b3d517b212a08603a6dc5857da0615461) in Minimal mode, CUDA SM120, loopback port 8897 |
| Context | 262,144 tokens configured, compaction at 210,000, 28 GiB host KV allocation |
| Sampling | Explicit medium reasoning, temperature 1, top-p 1. Seeds 113, 227 and 349 for the Pi sweep. Seed 113 for HARD-51 |
| Everyday tools | OMP or Pi with local model routing, optional skills and MCP tools |
| Evaluation | Four standard coding tools in Pi20. mini-SWE-agent 2.4.6 with Bash for HARD-51 |

**Check the actual weights.** The server still advertises `Inkling-2-Mini-Derisked` as its API ID. The selected model uses the original Thinking Machines checkpoint plus the community adapter. The merged shard SHA-256 must be `f93e47608f67cbf999a71f19692de8fce1e757e5d4d8b5934851b1902abda375`. The [merge code](recipe/checkpoint.py) verifies the inputs and expected output. The mixed NVFP4 and MXFP8 expert data stays unchanged.

## Why this configuration

I rotated three checkpoints across the same 20 [Pi tasks](https://github.com/jamesarslan/pi20-bench/blob/b8314412775d5c748f1f709f6d5d77b47a5f9e1b/reports/2026-12-12/TASKS.md) and three inference seeds. Each attempt had four minutes. A clean solve required both test groups to pass and Pi to exit normally before the deadline.

| Checkpoint on DUNNO 1.0.0 | Clean attempts | Timeouts | Recorded output tokens | Pi time |
| --- | ---: | ---: | ---: | ---: |
| Original Inkling-2-Mini | 58/60 | 2 | 377,510 | 1,782.40 s |
| My experimental Fusion adapter | 57/60 | 3 | 323,303 | 1,926.20 s |
| **Harness Hub Pi adapter** | **60/60** | **0** | **281,611** | **1,211.14 s** |

Those are 20 familiar tasks measured three times. I used them to choose a daily configuration. Fusion missed my release criteria, so it remains private. On the same Harness Hub weights, SGLang with DSpark was faster on the 58 attempts both stacks solved, but timed out twice. I preferred the configuration that finished every task.

[Per-seed results and charts](results/pi20/README.md) · [180 attempts](results/pi20/pi.csv) · [Runtime comparison](results/pi20/runtimes.csv) · [Decision log](docs/decisions.md)

## Reuse and attribution

This repository contains my [MIT-licensed code and notes](LICENSE), client setup, evaluation tools and measured results. Model weights, benchmark source, container images and third-party software come from their publishers and retain their own terms. [Pinned model revisions and hashes](recipe/sources.json) identify the exact inputs.

Thanks to Thinking Machines, Harness Hub, Inco, [Mladen Lotar and DUNNO contributors](https://github.com/lotar/dunno-engine), the [Pi](https://github.com/earendil-works/pi), [OMP](https://github.com/can1357/oh-my-pi) and [mini-SWE-agent](https://github.com/SWE-agent/mini-swe-agent) teams, and [Scale](https://labs.scale.com/leaderboard/swe_bench_pro_public_v2?tab=hard) for the public task set and reference results.

For comparisons, include your model revision, GPU, runtime, effort, limits and all attempted tasks. Please remove credentials, raw conversations and private code from reports.

[James Arslan](https://github.com/jamesarslan) · 13 December 2026
