# Sampling and context settings

[April 2026 archive](../README.md) · Historical test settings

The Qwen experiments used the hybrid 35B-A3B models. The notes recorded the same sampling profiles for both generations. The Gemma row came from a separate trial. These values document the experiment without implying an optimum for a different build or task.

| Model and task | Temperature | Top p | Top k | Min p | Presence penalty |
|---|---:|---:|---:|---:|---:|
| Qwen, thinking enabled, coding | 0.6 | 0.95 | 20 | 0 | 0 |
| Qwen, thinking enabled, general | 1 | 0.95 | 20 | 0 | 1.5 |
| Qwen, thinking disabled, general | 0.7 | 0.8 | 20 | 0 | 1.5 |
| Qwen, thinking disabled, reasoning | 1 | 1 | 40 | 0 | 2 |
| Gemma 4 31B IT | 1 | 0.95 | 64 | 0 | 0 |

Qwen's repeat penalty was 1.0. The earlier coding profile changed both temperature and presence penalty from the observed Ollama preset of 1.0 and 1.5. Repeated identifiers are normal in code, so the lower penalty was worth testing. No isolated experiment established which setting changed the results.

## What changed in practice

- On the 32 GB RTX 5090, Qwen3.5 ran at 131,072 tokens with f16 KV. The separate Qwen3.6 experiment used one 262,144-token slot with turbo3. Shorter contexts gave [Gemma 4](gemma4-findings.md) more working memory.
- The notes mention more small mistakes at 20K–40K tokens with q8_0 KV on Qwen3.5. No controlled quality sweep survives. See the [cache comparison](turboquant-findings.md) for what was actually measured.
- Changing the prompt template altered reasoning and structured output. In the extraction experiment the thinking override was scoped to each request so ordinary coding sessions kept their original settings.
- Both mainline runs used Flash Attention. The experiments did not include a matched run with it disabled.

## Model sources

| Model card | Conversion tested |
|---|---|
| [Qwen3.5-35B-A3B](https://huggingface.co/Qwen/Qwen3.5-35B-A3B) | [Unsloth GGUF](https://huggingface.co/unsloth/Qwen3.5-35B-A3B-GGUF) |
| [Qwen3.6-35B-A3B](https://huggingface.co/Qwen/Qwen3.6-35B-A3B) | [Unsloth GGUF](https://huggingface.co/unsloth/Qwen3.6-35B-A3B-GGUF) |
| [Gemma 4 31B IT](https://huggingface.co/google/gemma-4-31B-it) | [Unsloth GGUF](https://huggingface.co/unsloth/gemma-4-31B-it-GGUF) |

The trial used UD-Q4_K_XL weights. [Unsloth](https://github.com/unslothai/unsloth) maintains the quantization tooling. Model and conversion pages can change over time.
