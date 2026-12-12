# Gemma 4 31B IT on a 32 GB RTX 5090

[April 2026 archive](../README.md) · Mainline llama.cpp, f16 KV, 131,072-token context

| Recorded measurement | Gemma 4 31B IT | Qwen3.5-35B-A3B |
|---|---:|---:|
| Prompt processing | 1,954 tokens/s | 4,291 tokens/s |
| Generation | 61 tokens/s | 188 tokens/s |
| Weights | ~18,400 MiB | ~20,686 MiB |
| KV cache | ~11,400 MiB | ~2,560 MiB |
| Compute buffers | ~757 MiB | ~757 MiB |

Gemma used roughly 4.5 times as much cache memory at the same configured context. The original notes attributed about 10.2 GB to global attention and 1.2 GB to sliding-window attention with a 4,096-token window. The smaller weight file did not offset that difference.

The old 29,800 MiB Gemma total is the sum of weights and cache alone. Including the listed compute buffers gives about 30,557 MiB. The previously reported 2,800 MiB free was a separate reading. These approximations should not be used to predict a precise fit on another device.

## What the coding trial showed

The dense Gemma model produced a working result on the first attempt at the [single-file exercise](test-prompts.md). The first Qwen3.5 run needed follow-up work on wrapping and object cleanup. The report covers one example per model and cannot establish a general quality advantage.

The tests also recorded repeated prompt processing on Gemma during multi-turn work. Sliding-window attention, the cache implementation and request formatting could all affect reuse. The observations do not show that sliding-window models cannot cache prompts.

See the [sampling profiles and model cards](qwen35-parameter-tuning.md) for the actual parameters and [TurboQuant notes](turboquant-findings.md) for the separate Qwen experiments.
