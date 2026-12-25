# Local coding agents on one RTX 5090

[![Muse-Glimmer leads this 488-item local study](results/rtx5090-2026-study/cover.png)](results/rtx5090-2026-study/README.md)

I tested five model families on the same 32 GB RTX 5090. **Muse-Glimmer 1.5 30B with Pi-Agent v4** is my daily choice. The adapter gained 21 passes and lost three against stock at high effort. Nine gains came from function calling. Pi stayed at 19/20.

[Read the paper](results/rtx5090-2026-study/README.md) · [Interactive results](https://jamesarslan.com/rtx-5090-local-agents) · [Item outcomes](results/rtx5090-2026-study/audit/items.csv) · [Catalog](recipe/catalog.json) · [llms.txt](llms.txt)

## Choose a recipe

| Goal | Start here | Evidence |
|---|---|---|
| Daily coding, vision, Pi and OMP | [Muse v4](recipe/muse-glimmer-1.5/README.md) · [LoRA](https://huggingface.co/jamesarslan/Muse-Glimmer-1.5-30B-Pi-Agent-LoRA) | [411/488 at high, +3.69 pp](results/rtx5090-2026-study/paired.csv) |
| Concurrent work | [Muse swarm](recipe/muse-glimmer-1.5/README.md) | [205.4 aggregate tok/s at high](results/rtx5090-2026-study/audit/speed.json) |
| Eight agents at once | [Muse agents](recipe/muse-glimmer-1.5/README.md#many-agents-at-once), vLLM | [67 to 87 tok/s each](results/muse-agents-2026-12-23/README.md#rtx-5090) |
| Radeon RX 9070 XT 16 GB | [Muse on Linux with Vulkan](recipe/muse-glimmer-1.5/amd.md) | [60 to 67 tok/s, one agent](results/muse-agents-2026-12-23/README.md#radeon-rx-9070-xt) |
| M3 Max 48 GB | [Mac setup and SSH](recipe/muse-glimmer-1.5/mac.md) · [Merged GGUF](https://huggingface.co/jamesarslan/Muse-Glimmer-1.5-30B-Pi-Agent-GGUF) | [20/20 short checks](results/rtx5090-2026-study/audit/speed.json) |
| Tool dispatch with off or low effort | [Sabi v3](recipe/sabi-noema-1.5/README.md) · [LoRA](https://huggingface.co/jamesarslan/sabi-noema-1.5-Pi-Agent-LoRA) | [698/856 repeated attempts](results/rtx5090-2026-study/audit/items.csv) |
| Hybrid GPU and RAM | [NemoChonk 95B](recipe/nemochonk-95b/README.md) | [391/488 at high](results/rtx5090-2026-study/README.md) |
| Long-context tools | [Qwen4 Pi-Agent v5](recipe/qwen4/README.md) | [1,617/1,820 BFCL v3](results/qwen4-pi-v5/README.md) |
| Repository repair | [Inkling Max](benchmark/max-1.0.2/README.md) | [40/51 HARD-51](results/hard51-max/README.md) |
| Storage trade-offs | [DeepSeek V4.1 Flash](recipe/deepseek-v4.1-flash/README.md) | Separate feasibility review |

[Earlier experiments](archive/README.md) · [Qwen4 article](https://jamesarslan.com/qwen4-pi-agent) · [Inkling article](https://jamesarslan.com/inkling-rtx-5090)

Run `python -I -B verify.py` from this directory to check the records offline.

## Qwen4 Pi-Agent v5.0 for tool use

I wanted a coding agent that could decide when to call a tool and when to ask for a missing detail. I tested 22 adapters across five rounds. The version I released is about a quarter the size of v4.0 and loads alongside the two base GGUF shards.

On the same seven BFCL v3 splits, **errors fell from 443 to 203** compared with stock Qwen4. The new adapter fixed 276 cases and missed 36 that stock had right. It also finished 53 of 60 Pi20 attempts cleanly. The gain against v4 on BFCL was just 18 cases and remained uncertain after correcting for 16 comparisons. Stock still solved the most Aider Polyglot tasks.

[Run the 256K server](recipe/qwen4/README.md) · [Download the adapter](https://huggingface.co/jamesarslan/Qwen4-35B-A3B-Pi-Agent-LoRA/tree/v5.0) · [Paired results](results/qwen4-pi-v5/README.md) · [CSV](results/qwen4-pi-v5/paired.csv) · [JSON](results/qwen4-pi-v5/results.json) · [24-second film](https://jamesarslan.com/research/qwen4-pi-agent-v5/film.mp4)

[![Qwen4 Pi-Agent v5.0. 54% fewer BFCL errors compared with stock Qwen4, on one RTX 5090.](recipe/qwen4/cover.png)](https://jamesarslan.com/qwen4-pi-agent)

## Inkling on SWE-bench Pro V2 HARD-51

**Inkling-2-Mini-Derisked solved 40 of 51 tasks (78.43%) on SWE-bench Pro V2 HARD-51** on my 32 GB RTX 5090. I used DUNNO 1.0.2 Minimal, maximum reasoning and mini-SWE-agent 2.4.6. I used the released Derisked weights without an additional adapter.

I graded one saved patch per task. **37 passed on the first fresh replay** and three more passed after restoring dependencies in offline grading containers. Ten failed. One unresolved case received zero credit. A Windows update interrupted two starts before patch capture. Neither restarted task passed.

![SWE-bench Pro V2 HARD-51. This RTX 5090 run solved 40, DUNNO’s published RTX PRO 6000 run solved 39, Scale lists Sonnet 5.5 at the equivalent of 36 and the earlier local run solved 34.](results/hard51-max/01-comparison.png)

[Task CSV](results/hard51-max/tasks.csv) · [Special grading cases](results/hard51-max/checks.csv) · [Run metadata](results/hard51-max/evidence/run.json) · [Frozen protocol](results/hard51-max/PROTOCOL.md) · [Offline report](results/hard51-max/report.html)

[Scale lists Claude Sonnet 5.5 at 70.59%](https://labs.scale.com/leaderboard/swe_bench_pro_public_v2?tab=hard), equivalent to 36/51. [DUNNO reports 39/51 on an RTX PRO 6000](https://github.com/lotar/dunno-engine/blob/v1.0.2/BENCHMARKS.md#4-swe-bench-pro-v2-hard-51-authoritative-fresh-sandbox-patchreplayagent). Both are published references. I ran the two RTX 5090 configurations independently with one seed per setup. My Max run allowed 300 seconds per shell command, compared with the reported 60 seconds for Sonnet. These figures describe different systems and budgets. This is a local evaluation outside the official leaderboard.

### What changed on the 5090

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

### Reproduce an Inkling run

| Goal | Start with | What you need |
| --- | --- | --- |
| Reproduce the 40/51 setup | [Derisked, DUNNO 1.0.2 and Max](benchmark/max-1.0.2/README.md) | Linux or WSL2, NVIDIA Docker support and space for the task images |
| Serve the daily model | [Pinned downloads, merge and Docker build](recipe/README.md) | Linux or WSL2, Python 3.12–3.14, NVIDIA Docker support, roughly 100 GB free |
| Code against the local endpoint | [Isolated client profiles](clients/README.md) | Pi 1.8.0 or Oh My Pi 19.4.9 |
| Run the 20 development tasks | [Pi20 Bench](https://github.com/jamesarslan/pi20-bench) | A disposable environment with the test toolchains |
| Reproduce the earlier 34/51 setup | [Medium runner and image lock](benchmark/README.md) | Linux Docker, Python 3.13, substantial temporary storage |

Open the [offline report](results/hard51-max/report.html) in a browser after cloning to inspect individual task results and grading outcomes.

## Inkling for everyday coding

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

This repository contains my [MITNC-1.0-licensed code and notes](LICENSE), client setup, evaluation tools and measured results. Model weights, benchmark source, container images and third-party software come from their publishers and retain their own terms. Check the pinned revisions and hashes for [Inkling](recipe/sources.json) and [Qwen4](recipe/qwen4/sources.json). The [Qwen4 Pi-Agent adapter](https://huggingface.co/jamesarslan/Qwen4-35B-A3B-Pi-Agent-LoRA/tree/v5.0) is distributed separately under Apache 2.0.

Thanks to the Qwen, Unsloth and [llama.cpp](https://github.com/ggml-org/llama.cpp) teams, Thinking Machines, Harness Hub, Inco, [Mladen Lotar and DUNNO contributors](https://github.com/lotar/dunno-engine), the [Pi](https://github.com/earendil-works/pi), [OMP](https://github.com/can1357/oh-my-pi) and [mini-SWE-agent](https://github.com/SWE-agent/mini-swe-agent) teams, and [Scale](https://labs.scale.com/leaderboard/swe_bench_pro_public_v2?tab=hard) for the public task set and reference results.

For comparisons, include your model revision, GPU, runtime, effort, limits and all attempted tasks. Please remove credentials, raw conversations and private code from reports.

[James Arslan](https://github.com/jamesarslan) · 19 December 2026
