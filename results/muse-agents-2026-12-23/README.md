# Muse with one or many agents, 23 December 2026

These are speed runs on my own two cards with simulated coding sessions. They are separate from the [488-item study](../rtx5090-2026-study/README.md) and their figures cannot be compared with it. The load generator is not published.

## RTX 5090

Preset [`agents`](../../recipe/muse-glimmer-1.5/README.md#many-agents-at-once), vLLM, xhigh, 60 seconds per run. Output tok/s, one figure per run

| Agents at once | Each, median | Slowest agent | All together |
|---|---|---|---|
| 4 | 122 | 96 | 375 |
| 6 | 99 | 85 | 431 |
| 8 | 67, 85, 87 | 57, 64, 68 | 474, 537, 585 |
| 10 | 70, 69 | 58, 54 | 582, 545 |
| 12 | 55 | 45 | 573 |
| 16 | 47 | 42 | 644 |

Each agent held 8K to 60K tokens of source code. Two of them opened a new 60K session during the run. With 90K tokens each, eight agents wrote at 61 tok/s and ten at 52. With 120K each, eight wrote at 67. [All runs, llama.cpp included](rtx5090.json).

## Radeon RX 9070 XT

[Recipe](../../recipe/muse-glimmer-1.5/amd.md). Output tok/s at about 9K, 28K and 48K tokens of context, one run each, so differences below 10% mean little

| llama.cpp b13654 | Draft tokens | Writes |
|---|---|---|
| **Vulkan, IQ3_XXS + v4** | **4** | **67 / 65 / 60** |
| Vulkan, IQ3_XXS + v4 | 3 | 63 / 65 / 58 |
| Vulkan, IQ3_XXS + v4 | 5 | 63 / 67 / 55 |
| Vulkan, IQ3_XXS + v4 | 15 | 51 / 51 / 41 |
| Vulkan, IQ3_XXS without v4 | 4 | 63 / 58 / 66 |
| ROCm, IQ3_XXS without v4 | 4 | 52 / 50 / 48 |
| ROCm, IQ3_XXS + v4 | 11 | 47 / 49 / 53 |

ROCm read prompts 10 to 15% faster and wrote slower once the adapter was applied. [All runs](rx9070xt.json).
