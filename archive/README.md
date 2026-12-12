# Local inference experiments · April 2026

These notes preserve the earlier RTX 5090 coding experiments and a separate 96 GB GPU evaluation. They describe the builds available during testing. The [current project guide](../README.md) covers the active setup.

## What the RTX 5090 measured

The local system ran CUDA builds of [llama.cpp](https://github.com/ggml-org/llama.cpp) under WSL2 on Windows 11 with 32 GB of VRAM. All three models used Unsloth UD-Q4_K_XL weights. Rates are tokens per second. The context column gives the configured window. Actual prompt lengths cannot be inferred from that setting.

| Model | Runtime and KV cache | Context | Prompt processing | Generation |
|---|---|---:|---:|---:|
| Qwen3.5-35B-A3B | Mainline, f16 | 131,072 | 4,291 | 188 |
| Qwen3.5-35B-A3B | spiritbuun, turbo3 | 131,072 | 5,623 | 131 |
| Gemma 4 31B IT | Mainline, f16 | 131,072 | 1,954 | 61 |
| Qwen3.6-35B-A3B | TheTom, turbo3, adaptive mode 2 | 262,144 | Unrecorded | ~177 |

At 131K, the Qwen3.5 turbo3 run used about 1,830 MiB less KV memory. Prompt processing rose 31% while generation fell 30%. The runtime changed along with the cache format, so those differences cannot be attributed to compression alone.

**Correction to the original comparison.** The 188 and ~177 figures come from different models, engines, cache types and context sizes. They cannot establish a regression between model generations. The archive has no matched repeat trials or error bars.

## Research notes

| Topic | What survives from the experiments |
|---|---|
| [TurboQuant](research/turboquant-findings.md) | Cache memory, fork selection, quality evidence and its limits |
| [Sampling](research/qwen35-parameter-tuning.md) | Qwen3.5, Qwen3.6 and Gemma 4 settings used for different tasks |
| [Gemma 4](research/gemma4-findings.md) | Memory breakdown, prompt reuse and the first-pass programming exercise |
| [Coding exercises](research/test-prompts.md) | Four task briefs, outcomes and regression checks |
| [Tools](research/tool-ecosystem-comparison.md) | OpenCode, documentation retrieval, browser checks and chat clients |
| [AnythingLLM](research/anythingllm-integration.md) | Agent mode, schema validation and retrieval experiments |
| [96 GB GPU trials](research/cloud-server-findings.md) | Model changes, extraction quality and tool-calling failures |
| [Troubleshooting](research/mistakes-and-fixes.md) | What failed and how the failure was isolated |

The archive retains observations and public sources. Machine-specific configuration and obsolete launchers have been retired.
