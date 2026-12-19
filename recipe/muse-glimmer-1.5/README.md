# Muse-Glimmer 1.5 30B on one RTX 5090
![Pi-Agent v4](../../results/rtx5090-2026-study/cover.png)

[Study](../../results/rtx5090-2026-study/README.md) · [LoRA](https://huggingface.co/jamesarslan/Muse-Glimmer-1.5-30B-Pi-Agent-LoRA) · [Apple M3 Max guide](mac.md) · [Pinned inputs](sources.json)

Start with `daily`. One 32 GB RTX 5090 held UD-Q4_K_XL, the F16 v4 adapter, DFlash-2 with 16 draft tokens and a Q8 vision projector in about 21.5 GiB. Downloading requires roughly 20 GB. Install Python 3.11+, `hf` and a CUDA build of llama.cpp supporting Muse and draft-dflash2 (study build `e922afc`). From the repository root run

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

Match the client profile and effort to the chosen server preset. The server exposes slots. The client must issue concurrent requests. For xhigh the live profile reserves 32768 tokens for compaction. The scored xhigh run used a 24K output cap. Interactive defaults allow sampling, while the study protocol used temperature 0 and seed 42. Profile commands generate settings only. [Read the scored comparisons](../../results/rtx5090-2026-study/paired.csv).
