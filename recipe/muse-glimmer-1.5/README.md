# Muse-Glimmer 1.5 30B on one RTX 5090
![Pi-Agent v4](../../results/rtx5090-2026-study/cover.png)

[Study](../../results/rtx5090-2026-study/README.md) · [LoRA](https://huggingface.co/jamesarslan/Muse-Glimmer-1.5-30B-Pi-Agent-LoRA) · [Apple M3 Max guide](mac.md) · [Radeon RX 9070 XT guide](amd.md) · [Pinned inputs](sources.json)

Start with `daily`. For more than four agents at once use [`agents`](#many-agents-at-once). One 32 GB RTX 5090 held UD-Q4_K_XL, the F16 v4 adapter, DFlash-2 with 16 draft tokens and a Q8 vision projector in about 21.5 GiB. Downloading requires roughly 20 GB. Install Python 3.11+, `hf` and a CUDA build of llama.cpp supporting Muse and draft-dflash2 (study build `e922afc`). From the repository root run

```sh
python -I -B recipe/muse-glimmer-1.5/serve.py plan --preset daily
python -I -B recipe/muse-glimmer-1.5/serve.py fetch --preset daily
python -I -B recipe/muse-glimmer-1.5/serve.py start --preset daily
```

Use Ctrl+C to stop the server. In a second terminal run

```sh
python -I -B recipe/muse-glimmer-1.5/serve.py smoke
python -I -B recipe/muse-glimmer-1.5/serve.py profile --preset daily
export PI_CODING_AGENT_DIR="$HOME/.local/share/muse-glimmer-1.5/pi-daily"
pi --provider muse-llama --model muse-glimmer-1.5-30b --thinking high
```

PowerShell users can set `$env:PI_CODING_AGENT_DIR="$HOME/.local/share/muse-glimmer-1.5/pi-daily"`. Generate each profile once. For OMP use OpenAI completions at `http://127.0.0.1:10549/v1` with model ID `muse-glimmer-1.5-30b`. Existing Pi skills and MCP tools require their own configuration in an isolated profile. Web search sends queries outside your machine.

| Preset | Slots × context | Use |
|---|---|---|
| daily | 1 × 131072 | high, 411/488 |
| fast | 1 × 131072 | low, 359/428 without GPQA |
| xhigh | 1 × 131072 | GPQA 53/60, 406/488 overall |
| swarm | 4 × 32768 | Four separate clients, 205.4 aggregate output tok/s at high |
| long | 1 × 262144 | Text only, no projector |
| stock | 1 × 131072 | Same base without v4 |
| agents | 8 × 131072 | [Many agents at once](#many-agents-at-once), medium, vLLM in a container |

Match the client profile and effort to the chosen server preset. The server exposes slots. The client must issue concurrent requests. For xhigh the live profile reserves 32768 tokens for compaction. The scored xhigh run used a 24K output cap. Interactive defaults allow sampling, while the study protocol used temperature 0 and seed 42. Profile commands generate settings only. [Read the scored comparisons](../../results/rtx5090-2026-study/paired.csv).

## Many agents at once

`agents` runs vLLM in a container instead of llama.cpp. llama.cpp reads new prompts and writes in the same step, so one agent that opens a long session holds up all the others. Under the load below eight agents wrote at 12 tok/s each there and at 67 to 87 here. The preset uses the NVFP4 weights, the same v4 adapter applied at runtime, DFlash-2 with 5 draft tokens, vision and a 4-bit KV cache in every layer.

Run it in a Linux shell. I measured it in WSL2, which passes the GPU through `/dev/dxg`. Native Linux gets `--gpus all`, needs the NVIDIA Container Toolkit and is untested. Install Docker Engine in the same distribution and Python 3.11+ with venv. Plan for 20 GB of model files, 25 GB for the container image and nearly the whole card, about 29.4 GiB. From the repository root run

```sh
python3 -m venv "$HOME/.venvs/muse"
source "$HOME/.venvs/muse/bin/activate"
python -m pip install huggingface_hub
python -I -B recipe/muse-glimmer-1.5/serve.py plan --preset agents
python -I -B recipe/muse-glimmer-1.5/serve.py fetch --preset agents
python -I -B recipe/muse-glimmer-1.5/serve.py start --preset agents
```

The first start took 4 minutes, because kernels are compiled into `vllm/cache`. Later ones took about 80 seconds, including the hash check of every file. Ctrl+C stops the server and its container. If the terminal was closed, use `docker stop muse-5090`. In a second terminal run

```sh
python -I -B recipe/muse-glimmer-1.5/serve.py smoke
python -I -B recipe/muse-glimmer-1.5/serve.py profile --preset agents
export PI_CODING_AGENT_DIR="$HOME/.local/share/muse-glimmer-1.5/pi-agents"
pi --provider muse-llama --model muse-glimmer-1.5-30b --thinking medium
```

`smoke` and `profile` also work from Windows while the server runs in WSL2. Files already on disk can stay where they are. Point `MUSE_VLLM` at the folder that holds `base`, `draft` and `adapter`.

Output tok/s of each agent, measured on 23 December 2026

| Agents at once | `agents` | llama.cpp |
|---|---|---|
| 4 | 122 | 37, 38 |
| 6 | 99 | |
| **8** | **67, 85, 87** | 12 |
| 10 | 69, 70 | |
| 12 | 55 | |
| 16 | 47 | |
| 1, no new sessions | 169 | 169 |

Each number is the median agent in one 60-second run at xhigh, 30 seconds for the single agent. The agents took short tool-call steps on 8K to 60K tokens of source code, and two of them opened a new 60K session while the rest kept writing. The llama.cpp column is the merged Q4_K_M with 7 draft tokens and 4 slots, or 12 slots for eight agents. This is a heavier load than the short swarm checks above, so do not compare it with their 205.4 tok/s. Started from this recipe instead of my own script, eight agents wrote at 86 tok/s each at xhigh and at 90 at medium, one run each. The script's server gave 77 in the same hour. Repeated runs differ by up to 20 tok/s. [All runs](../../results/muse-agents-2026-12-23/README.md).

- **Use 8 at once and stop at 10.** Beyond that each agent slows down while the total hardly grows.
- **Sessions share about 1.4 million tokens of KV cache.** I tried about 1 million in use. The profile gives each session 131,072 tokens, so eight fit. For ten, lower `contextWindow` to about 100,000. A single session can go up to 262,144. Eight sessions with 90K to 120K tokens each wrote at 61 to 67 tok/s.
- **Quality is level within what 34 tasks can show.** On 34 agentic coding tasks at medium it passed 313 of 340 attempts over ten runs, against 95 of 102 over three runs with llama.cpp. A loss of about one task in 34 cannot be ruled out. The 488-item study was not repeated on vLLM.
- **Watch for miscopied names.** One task that splits a large module failed in 4 of 10 runs with this cache and in 0 of 8 with the others. A direct copying test showed no clear difference. If it happens to you, change `nvfp4` to `fp8` in `VLLM_PRESETS`. That was as fast up to ten agents, but leaves room for only about 800,000 tokens.
- **Keep a copy of the container image.** It is a pinned nightly build, and vLLM keeps only its latest 14 on Docker Hub. Save it by its tag with `docker save -o muse-vllm.tar vllm/vllm-openai:<tag>`, using the tag in [sources.json](sources.json). After `docker load`, `start` finds the tag and checks the image ID.
