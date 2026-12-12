# Pi20, deployment checks and external pilots

I compared the unmodified model, the public [Harness Hub adapter](https://huggingface.co/harness-hub/Inkling-2-Mini-pi-adapted) and Fusion, an experimental adapter I trained. I kept Fusion private. [How I chose the setup](../../docs/decisions.md) · [Run Pi20](../../clients/README.md) · [Benchmarks and prompts](https://github.com/jamesarslan/pi20-bench)

## Three-seed Pi comparison

**Fusion did not meet the predeclared criteria for a repeatable advantage over the original.**

Pi 1.8.0 ran 20 local repositories three times per checkpoint using DUNNO Engine 1.0.0 in Minimal mode on one RTX 5090. Each run used medium reasoning, temperature 1 and four coding tools. The three inference seeds were 113, 227 and 349. Checkpoint order rotated. A clean solve required both test suites to pass, normal Pi exit and no timeout. The same 20 tasks recur across seeds. These tasks were used during development and model selection.

| Checkpoint | Clean / 60 | Timeouts | Output tokens | Seconds | Tool calls | Errors |
|---|---:|---:|---:|---:|---:|---:|
| Original | 58 | 2 | 377,510 | 1,782.40 | 404 | 27 |
| Fusion | 57 | 3 | 323,303 | 1,926.20 | 406 | 20 |
| Harness Hub | 60 | 0 | 281,611 | 1,211.14 | 404 | 22 |

All attempts contribute to the totals. A timeout can leave an incomplete token count. Seconds cover Pi execution and exclude model loading and grading. Tool errors include failed test commands.

![Clean solves and recorded output tokens by seed](assets/pi-seed-outcomes.png)

### Paired differences

Each row compares Fusion with one control on the same repo and seed. Positive savings mean Fusion generated fewer tokens across the clean solves shared with that control.

| Control | Fusion wins / losses | Clean solve difference, pp | Shared solves | Matched token savings |
|---|---:|---:|---:|---:|
| Original | 2 / 3 | -1.7 (-5.0 to +0.0) | 55 | +9.8% (+2.6 to +16.5%) |
| Harness Hub | 0 / 3 | -5.0 (-10.0 to +0.0) | 57 | -6.5% (-21.1 to +3.4%) |

Parentheses give descriptive 95% bootstrap intervals over 50,000 resamples of the 20 repository IDs. All seeds and paired checkpoints for a repository stay together. The solve difference is in percentage points. These intervals cannot account for selection on the same tasks, new repositories or all sources of inference variance.

![Elapsed seconds, tool calls and errors by seed](assets/pi-seed-costs.png)

[All 180 attempts](pi.csv) · [Paired analysis](paired.py) · [Method](PI_PROTOCOL.md)

## Same Harness Hub checkpoint on two serving stacks

Each deployment ran the same 20 local repositories at three seeds. The DUNNO results reuse the main comparison. The SGLang DSpark trials were added after a promising six-task check. These measurements reflect each complete configuration.

![Three-seed comparison with the daily coding adapter](assets/daily.png)

| Seed | Deployment | Clean | Timeouts | Seconds | Tools | Errors | Recorded tokens | Shared clean | Shared seconds |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 113 | DUNNO 1.0.0 | 20/20 | 0 | 400.78 | 124 | 2 | 93,130 | 18 | 267.26 |
| 113 | SGLang + DSpark | 18/20 | 2 | 658.55 | 113 | 5 | 68,033 | 18 | 178.37 |
| 227 | DUNNO 1.0.0 | 20/20 | 0 | 388.43 | 138 | 15 | 94,735 | 20 | 388.43 |
| 227 | SGLang + DSpark | 20/20 | 0 | 224.40 | 115 | 6 | 70,925 | 20 | 224.40 |
| 349 | DUNNO 1.0.0 | 20/20 | 0 | 421.93 | 142 | 5 | 93,746 | 20 | 421.93 |
| 349 | SGLang + DSpark | 20/20 | 0 | 300.99 | 128 | 9 | 92,834 | 20 | 300.99 |
| All | DUNNO 1.0.0 | 60/60 | 0 | 1211.14 | 404 | 22 | 281,611 | 58 | 1077.62 |
| All | SGLang + DSpark | 58/60 | 2 | 1183.94 | 356 | 20 | 231,792 | 58 | 703.76 |

Shared times include only task and seed pairs that both deployments solved cleanly. All other totals include every attempt. DUNNO Minimal used DFlash2 with a 210K compaction threshold. SGLang used the eight-token DSpark drafter with a 32K context. The runs occurred at different times with different cache precision, templates and sampling implementations. They do not measure raw decode throughput or large-context correctness.

## Stock Inkling across deployments

All configurations used the original Inkling-2-Mini without a coding adapter. The six-task sample is a subset of a local development suite. Each attempt had the same tests and time limit, with medium reasoning and seed 113 requested.

![Session times on the RTX 5090](assets/deployments.png)

The subset shared by every scored setup includes 03, 07, 09, 13, 18. It was selected after observing results to show sensitivity to timeouts. Read the all-task totals first. The shared subset excludes failures and can make weaker setups look better.

| Setup | Clean / 6 | Timeouts | All 6, seconds | Shared 5, seconds | Shared output tokens |
|---|---:|---:|---:|---:|---:|
| SGLang | 6 | 0 | 223.00 | 170.44 | 16,042 |
| SGLang + DSpark | 6 | 0 | 100.85 | 48.03 | 15,409 |
| vLLM | Unscored | — | — | — | — |
| llama.cpp | 5 | 1 | 402.63 | 162.54 | 14,544 |
| Strata | 5 | 1 | 343.97 | 103.88 | 14,152 |
| DUNNO 1.0.1 | 6 | 0 | 104.06 | 79.44 | 17,524 |
| DUNNO 1.0.0 | 6 | 0 | 105.35 | 77.79 | 17,769 |

The times include tool execution and exclude model loading and grading. Output lengths differ between runs. Cross-runtime results measure each tested deployment as a whole. They cannot isolate the engine from speculative decoding, templates, quantization or caching. A model that solves a task with fewer tokens may be faster even at a lower decode rate. The bars use separate zero-based scales.

The 1.0.0 results are reused from the larger sweep. Concurrent archiving on this workstation may also affect timing. The DSpark check was added after the initial comparison to assess a second SGLang configuration.


## RTX 5090 runtime comparison

Each pair used six identical local Pi repositories, two per difficulty tier. Selection used a fixed hash of each task ID. All six attempts count toward elapsed time, including failed attempts. The original DUNNO 1.0.0 observations are a subset of the full runs above. They add no new trials.

![Six-task runtime comparison](assets/runtime-comparison.png)

| Runtime | Checkpoint | Seed | Clean / 6 | Timeouts | Seconds | Tool calls | Errors | Recorded tokens |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| SGLang | Original | 113 | 6 | 0 | 223.00 | 31 | 1 | 21,131 |
| SGLang | Fusion | 113 | 5 | 1 | 385.33 | 32 | 0 | 19,548 |
| SGLang | Harness Hub | 113 | 6 | 0 | 206.08 | 34 | 3 | 19,241 |
| SGLang | Original | 227 | 6 | 0 | 278.56 | 31 | 0 | 26,669 |
| SGLang | Fusion | 227 | 5 | 1 | 375.51 | 30 | 3 | 20,261 |
| SGLang | Harness Hub | 227 | 5 | 0 | 202.65 | 32 | 4 | 18,737 |
| SGLang | Original | 349 | 5 | 1 | 399.47 | 33 | 5 | 20,416 |
| SGLang | Fusion | 349 | 6 | 0 | 187.22 | 27 | 2 | 18,130 |
| SGLang | Harness Hub | 349 | 6 | 0 | 192.39 | 37 | 4 | 18,083 |
| vLLM | Original | 113 | Unscored | — | — | — | — | — |
| vLLM | Fusion | 113 | 6 | 0 | 231.91 | 36 | 3 | 22,690 |
| llama.cpp | Original | 113 | 5 | 1 | 402.63 | 29 | 2 | 21,429 |
| llama.cpp | Fusion | 113 | 6 | 0 | 257.69 | 40 | 2 | 22,797 |
| Strata | Original | 113 | 5 | 1 | 343.97 | 36 | 6 | 20,913 |
| Strata | Fusion | 113 | 5 | 1 | 329.11 | 35 | 3 | 18,661 |
| DUNNO 1.0.1 | Original | 113 | 6 | 0 | 104.06 | 39 | 3 | 23,494 |
| DUNNO 1.0.1 | Fusion | 113 | 6 | 0 | 104.67 | 38 | 3 | 22,895 |
| DUNNO 1.0.1 | Harness Hub | 113 | 6 | 0 | 80.24 | 37 | 2 | 17,090 |
| DUNNO 1.0.0 | Original | 113 | 6 | 0 | 105.35 | 36 | 1 | 24,310 |
| DUNNO 1.0.0 | Fusion | 113 | 6 | 0 | 154.14 | 34 | 4 | 22,152 |

![Independent runtime across three seeds](assets/runtime-replication.png)

### Reading the runtime results

The unit here is a **complete Pi session**, including file operations and test commands. The clock excludes server startup and subsequent grading. A tool error can be an expected failure during debugging. Generation counts on interrupted turns are lower bounds.

* **[SGLang](https://docs.sglang.io/cookbook/autoregressive/ThinkingMachines/Inkling-2-Mini)** and **[vLLM](https://recipes.vllm.ai/thinkingmachines/Inkling-2-Mini)** use the native checkpoints with static dense updates for the adapters. Each uses its own Inkling renderer and tool parser. The regular profiles used one slot, 32K context and no drafter. SGLang was build `0.5.24.dev1+gcd1dc28`. The vLLM build was `0.1.dev26393+gf247de72b` in WSL. In two separate starts with the original weights, vLLM disconnected after the first few calls on tasks 03 and 07. Both failed attempts are recorded. The other four tasks were left unrun and the deployment is unscored. The Fusion deployment completed all six. This does not establish a general vLLM limitation or a benefit of the adapter.
* **[llama.cpp](https://github.com/ggml-org/llama.cpp/pull/32694)** uses b13043 with [Unsloth mainline Q8](https://huggingface.co/unsloth/Inkling-2-Mini-GGUF/tree/45fd08764f2b0bf16b03a5483a80e5c7aaec8772/Mainline_Support), Q8 KV and no drafter. Before replacing the 288 target tensors, each matched the native BF16 original byte for byte. The rest of the GGUF was preserved. The GGUF represents some expert weights differently from the native checkpoint.
* **[Strata](https://github.com/Niko1221/Strata/releases/tag/v0.2.25)** uses the Windows CUDA 13 engine 0.1.73, SM120 fast mode, FP8 KV and DFlash2. Fast mode can change the internal precision.
* **[DUNNO 1.0.1](https://github.com/lotar/dunno-engine/releases/tag/v1.0.1)** uses a separate build with the 5090 defaults for cache and attention precision. Both DUNNO stacks use Minimal mode and the same DFlash2 drafter. Each version had a local build compatibility adjustment for an upstream patch. The four flags for full BF16 KV, FP8 attention, FP8 attention tensor cores and prefill tensor cores were enabled on 1.0.0 and disabled on 1.0.1.

The client requested medium effort and the stated seed. DUNNO logs also recorded both fields. Equivalent behavior across different samplers is unverified. Prompt formatting, cache precision, context limits, model representation and speculative decoding can all affect time and correctness. These six tasks provide a compatibility check and cannot establish a general engine ranking.

## External pilots on matched task IDs

The 12 December 2026 protocol selected six tasks per suite before local attempts. The comparison uses identical task IDs and different budgets. These are exploratory subsets and do not establish official leaderboard results or parity between systems.

![Local and published trial outcomes on the selected tasks](assets/external-pilots.png)

Local trials used DUNNO Minimal and mini-SWE-agent 2.0.0, medium reasoning effort, temperature 1 and seed 113. Each task had one attempt, 300 seconds, up to 32 model calls and 8,192 output tokens per call. Timeouts count as failures. The public score files do not establish matched time, cost or generation limits.

### SWE-bench Verified

The first six of 500 IDs sorted by the SHA-256 of the UTF-8 string `inkling-release-2026:` plus the ID were evaluated using SWE-bench 5.0.2. The published mini-SWE-agent 2.0.0 records dated 17 February 2026 give one result per task.

| Run | Model | Successful trials | Mean task success |
|---|---|---:|---:|
| Local | Original | 2/6 | 33.3% |
| Local | Fusion | 1/6 | 16.7% |
| Local | Harness Hub | 2/6 | 33.3% |
| Published | Claude Opus 4.6 | 4/6 | 66.7% |
| Published | Claude Sonnet 4.5 (high) | 4/6 | 66.7% |
| Published | GPT-5 mini | 5/6 | 83.3% |
| Published | GPT-5.2 (high) | 4/6 | 66.7% |

Chart columns in order

1. `scikit-learn__scikit-learn-13142`
2. `mwaskom__seaborn-3069`
3. `django__django-16901`
4. `astropy__astropy-13579`
5. `django__django-16454`
6. `sphinx-doc__sphinx-9281`

Local failures by outcome

- Original — no submission (4)
- Fusion — no submission (5)
- Harness Hub — no submission (4)

### Terminal-Bench 2.0

Six offline tasks were chosen by hand from 89. Local attempts used the original task verifiers. Published Terminus 2 scores include five explicit rewards per selected task. The Claude Opus jobs are dated 5 February 2026. The Codex entry does not specify a date in its job name. The rate averages the six per-task success fractions.

| Run | Model | Successful trials | Mean task success |
|---|---|---:|---:|
| Local | Original | 5/6 | 83.3% |
| Local | Fusion | 5/6 | 83.3% |
| Local | Harness Hub | 4/6 | 66.7% |
| Published | Claude Opus 4.6 | 25/30 | 83.3% |
| Published | GPT-5.3 Codex | 20/30 | 66.7% |

Chart columns in order

1. `cancel-async-tasks`
2. `constraints-scheduling`
3. `large-scale-text-editing`
4. `multi-source-data-merger`
5. `log-summary-date-ranges`
6. `query-optimize`

Local failures by outcome

- Original — failed tests (1)
- Fusion — failed tests (1)
- Harness Hub — failed tests (2)

### Published score files

- [swe-bench-verified / Claude Sonnet 4.5 (high)](https://raw.githubusercontent.com/SWE-bench/experiments/40f164d5b8f1d249bf95a6df8b74b577fd8e519d/evaluation/verified/20260217_mini-v2.0.0_claude-4-5-sonnet-high/per_instance_details.json)
- [swe-bench-verified / Claude Opus 4.6](https://raw.githubusercontent.com/SWE-bench/experiments/40f164d5b8f1d249bf95a6df8b74b577fd8e519d/evaluation/verified/20260217_mini-v2.0.0_claude-4-6-opus/per_instance_details.json)
- [swe-bench-verified / GPT-5.2 (high)](https://raw.githubusercontent.com/SWE-bench/experiments/40f164d5b8f1d249bf95a6df8b74b577fd8e519d/evaluation/verified/20260217_mini-v2.0.0_gpt-5-2-high/per_instance_details.json)
- [swe-bench-verified / GPT-5 mini](https://raw.githubusercontent.com/SWE-bench/experiments/40f164d5b8f1d249bf95a6df8b74b577fd8e519d/evaluation/verified/20260217_mini-v2.0.0_gpt-5-mini/per_instance_details.json)
- [terminal-bench-2.0 / Claude Opus 4.6 / 2026-02-05__16-08-28](https://huggingface.co/datasets/harborframework/terminal-bench-2-leaderboard/resolve/572b2614be2c0cb2527e14f5b1e4026f1072e6c1/submissions/terminal-bench/2.0/Terminus2__Claude-Opus-4.6/2026-02-05__16-08-28/result.json)
- [terminal-bench-2.0 / Claude Opus 4.6 / 2026-02-05__17-41-47](https://huggingface.co/datasets/harborframework/terminal-bench-2-leaderboard/resolve/572b2614be2c0cb2527e14f5b1e4026f1072e6c1/submissions/terminal-bench/2.0/Terminus2__Claude-Opus-4.6/2026-02-05__17-41-47/result.json)
- [terminal-bench-2.0 / GPT-5.3 Codex / terminus-gpt-5.3-codex-5x](https://huggingface.co/datasets/harborframework/terminal-bench-2-leaderboard/resolve/572b2614be2c0cb2527e14f5b1e4026f1072e6c1/submissions/terminal-bench/2.0/Terminus2__GPT-5.3-Codex/terminus-gpt-5.3-codex-5x/result.json)

The terminal verifiers used the task test files with the dependency bootstrap replaced by an offline Python 3.13 environment. The SWE grader applied submitted patches to fresh task containers. Every unmodified task failed and every reference passed in separate containers.


## Reproduce the comparison

From the repository root, run the following in a Python environment with NumPy installed.

```bash
python results/pi20/paired.py results/pi20/pi.csv
```

Compare the result with [paired.json](paired.json). See [all nine runs](summaries.json), the [Pi protocol](PI_PROTOCOL.md), the [external protocol](EXTERNAL_PROTOCOL.md), and the [published comparison sources](SOURCES.md).

## Columns and scope

* **pi.csv** has one row per model, seed and repository. Zero exit codes indicate successful Pi, visible test and hidden test exits. The binary clean flag additionally excludes timeouts. Trace hashes identify the private local artifacts. Request and response counts can differ on interrupted turns.
* **external.csv** has one row per local model and external task. The image digest identifies the Linux environment. The status field describes agent termination. The grade field records whether a patch or filesystem was tested. Only a passing verifier counts. All 12 untreated environments failed the controls and each reference passed in a separate container.
* **runtimes.csv** follows the [runtime protocol](RUNTIME_PROTOCOL.md). The DUNNO 1.0.0 entries here also appear in pi.csv. Do not combine the two files as independent trials. Checkpoint hashes identify the exact tested shard or GGUF. Only completed six-repository groups with observed tool use appear as scored runs in the charts.
* **daily.csv** pairs the main Harness Hub trials with the [DSpark follow-up](DAILY_PROTOCOL.md). **deployments.csv** repeats the seed 113 original trials from runtimes.csv and adds the [DSpark stock check](SPECULATION_PROTOCOL.md) under the server ID `draft`. These overlapping tables help compare deployments. Count each task, seed, model and deployment only once.
* Local generation used a single workstation. Model changes, grading, test-container setup and file downloads are outside the Pi timers. During part of the Pi sweep CPU and disk resources were shared with preparation of the external task environments. Compare wall time cautiously. A fixed sampling seed does not guarantee bitwise replay.
* No benchmark solutions, prompts, model conversations, credentials or user files are included. These records support recomputation of the comparisons. Re-running local Pi tasks also requires the [original fixture suite](https://github.com/jamesarslan/pi20-bench/tree/b8314412775d5c748f1f709f6d5d77b47a5f9e1b).
