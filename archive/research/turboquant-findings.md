# TurboQuant on the RTX 5090

[April 2026 archive](../README.md) · CUDA, SM120, 32 GB

## Qwen3.5-35B-A3B at 131,072 tokens

The earlier experiment changed both runtime and KV format. Both builds used the same weight format. The process logs recorded these approximate allocations.

| Component | Mainline f16 | spiritbuun turbo3 |
|---|---:|---:|
| Model | 20,686 MiB | 20,686 MiB |
| KV cache | 2,560 MiB | 730 MiB |
| Compute buffers | 757 MiB | 757 MiB |
| Reported free memory | 6,100 MiB | 8,430 MiB |
| Prompt processing | 4,291 tokens/s | 5,623 tokens/s |
| Generation | 188 tokens/s | 131 tokens/s |

The cache shrank by about 3.5×. Free memory rose by 2,330 MiB, which exceeds the measured cache saving by 500 MiB. The readings include other allocations and cannot serve as a closed memory budget. The faster prompt processing and slower generation point in opposite directions, so an end-to-end agent run would be needed to establish the net effect.

## Qwen3.6-35B-A3B at 262,144 tokens

The [TheTom fork](https://github.com/TheTom/llama-cpp-turboquant) recognized the hybrid architecture in this trial. With one slot, turbo3 and `TURBO_LAYER_ADAPTIVE=2`, the 21 GB weight file produced a reported load near 25 GB. Generation reached about 177 tokens/s. One tool-call example reached 162 tokens/s and returned structured arguments. A single valid call says little about longer tool sequences.

The test notes describe 30 recurrent layers and 10 full-attention layers. The recurrent state is separate from traditional KV storage. Compressing the latter affects only part of the total working set.

## Distinguishing the forks and evidence

- The [spiritbuun fork](https://github.com/spiritbuun/buun-llama-cpp) supplied the historical Qwen3.5 turbo3 run. The project has since changed its repository name.
- The [Madreag fork](https://github.com/Madreag/turbo3-cuda) loaded the larger Qwen3.5 conversion in the [96 GB trials](cloud-server-findings.md). The old notes cited 13–69% faster decode at 32K in fork comparisons. The configurations varied and those percentages do not describe the local 35B comparison.
- A separate fork benchmark used **Qwen3.5-27B**. The archived perplexities were 5.8375 for q8_0, 5.8323 for uniform turbo3 and 5.7690 for layer-adaptive mode 1. The reported deltas when removing rotation or norm correction were +6.8% and +12% respectively. These measurements do not establish coding accuracy for the 35B models.
- The archive contains no turbo3 measurements for either Gemma 4 model. Earlier projections of Gemma memory savings were speculative.

## Research background

[Google Research’s TurboQuant overview](https://research.google/blog/turboquant-redefining-ai-efficiency-with-extreme-compression/) describes a rotated representation and a correction for quantization error. The [QJL paper](https://arxiv.org/abs/2406.03482) covers the one-bit projection technique. The CUDA forks used their own kernels and layer policies, so the name alone does not specify a storage format or quality level. [MLX-VLM discussion #858](https://github.com/Neywa-Labs/mlx-vlm/pull/858) documents a separate implementation effort.
