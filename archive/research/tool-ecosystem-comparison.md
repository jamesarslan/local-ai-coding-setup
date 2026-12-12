# Tools used in the coding experiments

[April 2026 archive](../README.md)

The experiments separated model serving, repository access, document retrieval and browser verification. A locally served model could still make use of tools that contacted external services.

| Component | Role in the trials |
|---|---|
| [llama.cpp](https://github.com/ggml-org/llama.cpp) | Served GGUF weights through the OpenAI-compatible API in llama-server |
| [Ollama](https://ollama.com) | Managed model imports and registry models with a separate runtime and API |
| [OpenCode](https://github.com/anomalyco/opencode) | Searched files, applied edits and ran local checks |
| [Context7](https://context7.com) | Supplied library documentation through MCP |
| [Chrome DevTools MCP](https://github.com/ChromeDevTools/chrome-devtools-mcp) | Inspected a running page and checked interactions and console errors |
| [Open WebUI](https://github.com/open-webui/open-webui) | Provided a chat interface for model checks |
| [AnythingLLM](https://github.com/Mintplex-Labs/anything-llm) | Combined indexed documents and an opt-in agent workflow |

## What mattered in practice

**Serving.** Client settings depended on the API. A model registered with Ollama was separate from the model loaded in llama-server. Before comparing results, the trials checked the model identifier, prompt template, sampling defaults and context actually reported by the selected runtime.

**Tool selection.** The coding client already exposed a set of roughly ten tools. Each additional schema consumed prompt space. The single-file exercise needed only local tools. The dashboard exercise benefited from current API documentation, and the board exercise required a real drag-and-drop check. See the [four exercise briefs](test-prompts.md).

**Browser access.** Launching an isolated browser and attaching to an existing one exposed different state. An isolated profile kept unrelated tabs and signed-in sessions out of the tests. A successful page load alone did not establish that edits persisted after refresh.

**Retrieval.** A chat response grounded in an indexed passage did not establish that the assistant could invoke a tool. The [retrieval notes](anythingllm-integration.md) describe the checks for each step.
