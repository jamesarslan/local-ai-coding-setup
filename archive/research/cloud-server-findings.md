# Experiments on a 96 GB RTX PRO 6000

[April 2026 archive](../README.md) · Ubuntu 24.04, CUDA 13.0, SM120

These trials used a different machine from the RTX 5090 tests. Context sizes below describe server settings. The logs do not establish how much context was available to each simultaneous request.

## Gemma 4 31B IT

The Q8_0 weights occupied about 32.6 GB. The server ran with a 131K context setting and two slots. Ordinary chat worked. During document extraction, reasoning text sometimes appeared alongside the requested JSON. Disabling thinking for extraction requests helped keep the response parseable while retaining the original chat profile.

## Qwen3.5-122B-A10B

One Q4_K_M conversion of about 75 GB produced more than 3,000 reasoning tokens in response to a greeting. A later trial used [Unsloth's UD-Q4_K_XL conversion](https://huggingface.co/unsloth/Qwen3.5-122B-A10B-GGUF), approximately 72 GB. The [Madreag build](https://github.com/Madreag/turbo3-cuda) loaded it with CUDA libraries preloaded, turbo3 cache, two slots and a 131K context setting. Reported memory use was about 77 GB.

Ordinary chat improved in that trial, but the model repeated a file operation during the agent check. Both the runtime and conversion changed. The evidence cannot isolate a cause. See the [original model card](https://huggingface.co/Qwen/Qwen3.5-122B-A10B).

## Gemma 4 26B-A4B

The Q8_0 weights occupied about 26.9 GB. The server reported roughly 30.5 GB loaded with four slots and a 262K context setting. One sample reached 162 tokens/s. A separate [tool check](anythingllm-integration.md) produced one valid invocation and stopped. Neither observation establishes sustained throughput or multi-step reliability.

## Extraction boundary

One workflow used hosted [Mistral OCR](https://docs.mistral.ai/studio/document-processing) through MCP to turn a document into text. A locally served model converted the text into structured fields. Parsing and schema checks were still necessary. The OCR step transmitted documents to an external provider, so this workflow required permission to share the input.
