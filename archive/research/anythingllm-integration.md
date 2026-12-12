# Retrieval and tool calls in AnythingLLM

[April 2026 archive](../README.md) · [AnythingLLM project](https://github.com/Mintplex-Labs/anything-llm) · [Agent troubleshooting](https://docs.anythingllm.com/agent-not-using-tools)

The experiment used LanceDB for document storage and nomic-embed-text-v1.5 for embeddings. Ordinary workspace chat retrieved passages from indexed documents. Tool use required a separate agent session. Retrieving the right document therefore established only that the retrieval path worked.

## What changed the result

An early workspace prompt defined a narrow document-answering role. Explicitly listing the available operations and telling the model to stop after one successful operation helped isolate tool behavior. The useful diagnostic was a single harmless operation with an observable result. A sentence claiming success was insufficient.

| Model | Observed behavior in this setup |
|---|---|
| Qwen3.5-122B-A10B | Repeated the same write four times |
| Qwen3.5-35B-A3B | Sometimes declined straightforward calls or repeated them |
| Qwen3.6-35B-A3B | Completed simple calls more reliably in the trials, with occasional multi-step failures |
| Gemma 4 26B-A4B | Made one valid call and stopped in the recorded example |
| Gemma 4 31B IT | No comparable agent trial recorded |

These were exploratory checks. Differences in templates, server builds and tool definitions prevent a ranking by model size. The [96 GB GPU trials](cloud-server-findings.md) describe the separate chat and extraction results.

## How to isolate a failure

1. Confirm that the agent session can see the intended tool. For stdio, the client process must be able to launch the server in its own environment. The container could not launch an executable installed only on its host. HTTP or SSE transports used a separate service.
2. Reload the client after changing the tool list and inspect the schema it discovers.
3. Check the actual argument types. In a separate coding session, the model supplied a string containing JSON where `todowrite` expected an array.
4. Verify the operation and returned result. Count retries and duplicate side effects independently from whether the final reply looks correct.
