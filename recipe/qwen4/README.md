# Qwen4 Pi-Agent v5.0 on one RTX 5090

Use Pi with a local Qwen4-35B-A3B model, a **25.87 MiB rank-8 LoRA** and a CUDA build of llama.cpp. The adapter loads at startup. The two base files stay unchanged. These instructions cover text and tool calls on Windows, Linux and WSL2.

[Interactive study](https://jamesarslan.com/qwen4-pi-agent) · [Results and limitations](../../results/qwen4-pi-v5/README.md) · [File hashes](sources.json) · [v5.0 release](https://huggingface.co/jamesarslan/Qwen4-35B-A3B-Pi-Agent-LoRA/tree/v5.0) · [Inkling daily setup](../README.md)

## 1. Choose one preset

| Preset | Base GGUF | Context | MTP draft limit | Use it for |
| --- | --- | ---: | ---: | --- |
| `long` (default) | UD-IQ4_XS | 262,144 | 5 | My recommended starting point for long sessions on 32 GB |
| `compact` | UD-IQ4_XS | 131,072 | 3 | Less cache pressure and the context and draft settings used for the live coding tests |
| `desktop` | UD-Q4_K_XL | 262,144 | 5 | The larger quantization I use on my Windows desktop |

For another preset, append `--preset compact` or `--preset desktop` to **fetch, verify, plan, start and profile**. Keep the preset the same in both terminals. The first two share one download. The desktop preset needs another pair of files.

**The 256K recipe is for serving.** I used UD-IQ4_XS in all three arms of the [paired comparison](../../results/qwen4-pi-v5/paired.csv). For the single-turn BFCL v3 evaluation I used a 65,536-token context, greedy decoding and thinking off. The live coding runs had separate prompts, seeds and limits. My recorded 268 tokens/s came from a separate 60-prefix decode test. The desktop quantization has no score in that table.

## 2. Get the runtime and weights

Use Python 3.11+ and the [llama.cpp b13043 release](https://github.com/ggml-org/llama.cpp/releases/tag/b13043) with NVIDIA CUDA support. The [pinned source](https://github.com/ggml-org/llama.cpp/tree/6606b17dd38199a6320ea788536ab14007ebe60c) is an alternative if you build locally. Put `llama-server` on PATH or set `LLAMA_SERVER` to its full executable path. On Windows, keep its runtime DLLs alongside the executable.

I use a 32 GB RTX 5090 and 64 GB system RAM. Leave room for both base shards, the adapter and the download cache. Allow about **40 GB of disk per quantization**. Roughly 11.5 GB of model data sits in host memory for the Engram table. Stop other GPU servers before starting this one. If [Inkling is running](../README.md#later-sessions), close the clients and stop it in its own environment.

Run these commands from the repository root in an environment where `python` is Python 3.11 or newer. Only the download step needs the Hugging Face CLI. Use the same environment for `python` and `hf`.

```sh
python -m pip install huggingface_hub==2.6.0
llama-server --version
python -I -B recipe/qwen4/serve.py plan
python -I -B recipe/qwen4/serve.py fetch
```

If you set `LLAMA_SERVER` instead of PATH, check the version using that executable. The launcher prints the arguments in Bash syntax with `plan`. Use `start` directly on either OS. It passes the arguments to the executable without shell expansion.

`fetch` retrieves just two shards of the [pinned Unsloth GGUF](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF/tree/3260a77d6f04ad2a5b227b1915b6a1d148140fad) and the [versioned adapter](https://huggingface.co/jamesarslan/Qwen4-35B-A3B-Pi-Agent-LoRA/tree/7dd76ade63c4ddfab6c46a54b120afe3379ca4bf). It checks the byte count and SHA-256 for each file. A mismatch stops the process and leaves the existing file in place. To repeat the checks offline, run `python -I -B recipe/qwen4/serve.py verify`.

<details>
<summary>Reuse existing downloads or upgrade from v4.0</summary>

Set these environment variables to absolute paths before running the commands. The defaults are under your home directory. No model files belong in this repository.

| Variable | Default | Contents |
| --- | --- | --- |
| `QWEN4_HOME` | `~/.local/share/qwen4-pi-v5` | Local data and separate Pi profiles |
| `QWEN4_BASE` | `$QWEN4_HOME/base` | Parent of `UD-IQ4_XS/` or `UD-Q4_K_XL/` |
| `QWEN4_LORA` | `$QWEN4_HOME/adapter` | Directory containing `Qwen4-35B-A3B-Pi-Agent-v5-LoRA-F16.gguf` |

If you already have the pinned base from v4.0, point `QWEN4_BASE` at its parent directory and run `fetch`. The loader reuses matching files. The v5 adapter has its own filename, so the v4 file can stay in place. If you have an older standalone Pi-Agent GGUF with the adapter merged in, use the unmodified base files listed above.

</details>

## 3. Start the server and check a tool call

In terminal one, run the following command and wait for the model to load. Startup includes a full file hash check.

```sh
python -I -B recipe/qwen4/serve.py start
```

Leave this terminal open. The server listens on **127.0.0.1:10540** with one slot and the web UI off. Use it on a trusted single-user machine. The endpoint has no authentication. The launcher leaves any existing listener alone. Use **Ctrl+C** in this terminal to stop your server.

In terminal two, from the repository root, run the following check.

```sh
python -I -B recipe/qwen4/serve.py smoke
```

The check expects the server to advertise `qwen4-35b-a3b-pi` and propose exactly one `echo_tag` call with `{"tag":"QWEN_OK"}`. It validates the returned JSON without executing any tool. A successful response shows that the endpoint and tool format work. To identify the weights, use the file checks and server startup log.

## 4. Connect an isolated Pi client

Install the tested Pi version if needed. Create the profile once per preset. The helper refuses to replace an existing profile.

```sh
npm install -g --ignore-scripts @earendil-works/pi-coding-agent@1.8.0
python -I -B recipe/qwen4/serve.py profile
```

Set the profile path in terminal two. Substitute the path printed by `profile` if you selected a different preset or home. Use a fresh terminal for the client and close it when you switch back to another setup.

**Bash**

```bash
export PI_CODING_AGENT_DIR="$HOME/.local/share/qwen4-pi-v5/pi-long"
```

**PowerShell**

```powershell
$env:PI_CODING_AGENT_DIR = "$HOME/.local/share/qwen4-pi-v5/pi-long"
```

Check the route first. This command works in either shell.

```sh
pi --offline --no-context-files --no-mcp --no-extensions --no-skills --no-session --no-tools --model qwen4-llama/qwen4-35b-a3b-pi --thinking medium --print "Reply with exactly QWEN_OK."
```

For coding, switch to a project directory you trust. This interactive command enables Pi’s built-in tools, including file changes and shell commands.

```sh
pi --offline --no-mcp --no-extensions --no-skills --model qwen4-llama/qwen4-35b-a3b-pi --thinking medium
```

The profile routes requests to `http://127.0.0.1:10540/v1`. Its `offline` API key is a placeholder for Pi. The server sets a 3,072-token reasoning budget and a 16,384-token output limit. The Pi compatibility settings omit the separate `reasoning_effort` API field. Offline routing alone does not isolate a shell from your files or network.

## If something fails

| Symptom | Check |
| --- | --- |
| `hf` or `llama-server` missing | Activate the Python environment, or supply the absolute path in `LLAMA_SERVER`. |
| Unexpected size or checksum | Compare the filename and revision against [sources.json](sources.json). Use a new download directory to keep the original file. |
| GPU allocation failed | Stop competing GPU jobs, keep the Engram table on CPU and try `--preset compact`. Use the matching Pi profile. |
| Tool check failed | Check the model alias, `--jinja`, the server build and both shards. Loading can take time after hashing. |
| Pi still shows Inkling | Check `PI_CODING_AGENT_DIR` in the current terminal and the model selector. Inkling listens on port 8897. |

[Back to all recipes](../../README.md) · [Run the offline launcher tests](test_serve.py)
