# Local coding on one RTX 5090

**[Build the server](recipe/README.md) · [Connect Pi or OMP](clients/README.md) · [See the experiments](docs/decisions.md) · [Check the results](results/hard51/README.md) · [Earlier research](archive/README.md)**

I wanted a coding assistant I could run on my own desktop. After comparing checkpoints, adapters and serving engines, I kept **Inkling-2-Mini with Harness Hub’s Pi adapter**, served by **DUNNO 1.0.0 Minimal** on a single 32 GB RTX 5090.

It solved **34 of 51** tasks on SWE-bench Pro V2 HARD-51. [Scale reports 70.59% for Claude Sonnet 5.5](https://labs.scale.com/leaderboard/swe_bench_pro_public_v2?tab=hard), equivalent to 36 of 51. I ran Inkling at medium effort. Scale ran Sonnet at xhigh. That two-task gap describes this one comparison. It cannot establish that the models are interchangeable.

![One RTX 5090 solved 34 of 51. Scale’s Sonnet 5.5 result corresponds to 36 of 51. Other published mini-SWE-agent results include Gemini 4 Argon, Gemini 3.8 Flash and Claude Haiku 5.5.](results/hard51/01-5090-vs-cloud.png)

[All 51 outcomes](results/hard51/evidence/tasks.csv) · [Grading notes](results/hard51/evidence/README.md) · [All 18 published reference scores](results/hard51/03-full-context.png) · [Sources](results/hard51/scores.csv)

## Start here

| Goal | Start with | What you need |
| --- | --- | --- |
| Check the numbers | `python -I -B verify.py` | Python 3.11+, no GPU or network |
| Serve the model | [Pinned downloads, merge and Docker build](recipe/README.md) | Linux or WSL2, Python 3.12–3.14, NVIDIA Docker support, roughly 100 GB free |
| Code against the local endpoint | [Isolated client profiles](clients/README.md) | Pi 1.8.0 or Oh My Pi 19.4.9 |
| Run the 20 development tasks | [Pi20 Bench](https://github.com/jamesarslan/pi20-bench) | A disposable environment with the test toolchains |
| Run HARD-51 | [Public runner and image lock](benchmark/README.md) | Linux Docker, Python 3.13, substantial temporary storage |

```bash
git clone https://github.com/jamesarslan/local-ai-coding-setup.git
cd local-ai-coding-setup
python -I -B verify.py
```

The offline check recomputes headline counts from the published tables, validates the 51 task IDs and image digests, and checks file integrity. Running the model and executing the tests are separate steps. The [server guide](recipe/README.md) walks through the large downloads, a CPU merge, a CUDA build and an authenticated request.

## What runs on the desktop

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

## What happened on HARD-51

I ran every [public HARD-51 task](https://github.com/scaleapi/SWE-bench_Pro-os/tree/66f92766bba642462d4bbe5479e83f91f9211862/v2) once, with up to two concurrent agents sharing the GPU. Generation and the initial grades took **3h 33m 51s**, excluding setup and later rechecks.

- **31** patches passed fresh replay initially.
- **3** more passed after I restored missing dependencies in fresh graders. The original patches for tasks 22, 24 and 51 stayed unchanged.
- **16** failed. **1** remained unresolved and earned zero credit. All 51 count toward the score.

![Task-by-task chart of 31 initial passes, 3 after dependency restoration, 16 failures and one unresolved check.](results/hard51/02-fresh-replay.png)

This is an independent desktop run. [DUNNO’s reported 39/51](https://github.com/lotar/dunno-engine/blob/v1.0.1/BENCHMARKS.md#4-swe-bench-pro-v2-hard-51-authoritative-fresh-sandbox-patchreplayagent) used a different checkpoint, an RTX PRO 6000, max effort and 300 seconds per shell command. I used 60 seconds. The [1.0.1 release note](https://github.com/lotar/dunno-engine/releases/tag/v1.0.1) also reports a separate 39-task subset. I did not use that subset for this chart.

## Reuse and attribution

This repository contains my [MIT-licensed code and notes](LICENSE), client setup, evaluation tools and measured results. Model weights, benchmark source, container images and third-party software come from their publishers and retain their own terms. [Pinned model revisions and hashes](recipe/sources.json) identify the exact inputs.

Thanks to Thinking Machines, Harness Hub, Inco, [Mladen Lotar and DUNNO contributors](https://github.com/lotar/dunno-engine), the [Pi](https://github.com/earendil-works/pi), [OMP](https://github.com/can1357/oh-my-pi) and [mini-SWE-agent](https://github.com/SWE-agent/mini-swe-agent) teams, and [Scale](https://labs.scale.com/leaderboard/swe_bench_pro_public_v2?tab=hard) for the public task set and reference results.

For comparisons, include your model revision, GPU, runtime, effort, limits and all attempted tasks. Please remove credentials, raw conversations and private code from reports.

[James Arslan](https://github.com/jamesarslan) · 12 December 2026
