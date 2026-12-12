# Troubleshooting the April builds

[April 2026 archive](../README.md)

These incidents explain why a build or test result changed. Flags and compatibility refer to the versions tested in April 2026.

## Runtime and model loading

| Symptom | What helped in the recorded trial |
|---|---|
| Flash Attention flag failed on llama.cpp b8467 | That build expected an explicit value after `-fa`. Its own help text identified the accepted form. |
| A fork failed to recognize Qwen's hybrid architecture | Checking for `LLM_ARCH_QWEN3NEXT` support and recurrent-state handling exposed the incompatibility before testing cache settings. |
| A server rejected turbo3 cache settings | Only specific [forks](turboquant-findings.md) implemented that format. Mainline settings differed. |
| Gemma 4 tool calls failed to parse | Rebuilding with tokenizer fixes available after April 3 changed the result. Template and parser versions mattered alongside the model. |
| An Unsloth GGUF failed to import on Windows | Ollama 0.18.2 failed on that file. Loading it in llama-server isolated the import path as a possible cause. This did not establish incompatibility with other conversions. |

## Launch environment

A systemd launch stripped quotation marks from a JSON override for `enable_thinking`. Checking the arguments received by the process explained why interactive and managed sessions differed. Applying the setting to individual extraction requests also avoided changing ordinary chat behavior.

Moving a desktop wrapper invalidated its shortcut. Separately, a Windows path passed through a WSL shell changed meaning after quoting and path translation. Checking the working directory and file visibility from the process that actually consumed the argument isolated both issues.

## Agent and application checks

- A workspace answered from documents even though the task required a tool. Switching to the [agent session](anythingllm-integration.md) and inspecting discovered tools distinguished missing capabilities from a model refusal.
- A `todowrite` call supplied serialized JSON instead of an array. The schema rejected it before any action took place.
- A browser check targeted the wrong instance because the client launched a new session. Verifying the page identity first made the interaction check meaningful.
- In a separate Pygame attempt, a constructor omitted the radius used during collision checks. Creating an object and exercising a collision caught a failure that syntax checking missed. This case was separate from the [first-pass comparison](test-prompts.md).
