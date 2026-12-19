# Sabi-Noema-1.5 (27B LoopRes R=2) + Pi-Agent LoRA on one RTX 5090

Use Pi 1.10.0 against **`sabicap/sabi-noema-1.5`** (27B dense hybrid with `LoopRes R=2` recurrent transformer depth) plus the **Pi-Agent Rank-16 F16 LoRA (`222.7 MiB`)** on one 32 GB RTX 5090.

[Download the v3 adapter](https://huggingface.co/jamesarslan/sabi-noema-1.5-Pi-Agent-LoRA) · [Item-level evidence](../../results/rtx5090-2026-study/audit/items.csv)

![Sabi v3](../../results/rtx5090-2026-study/sabi.png)

The three-seed consensus reached 352/428 at off and 346/428 at low, together 698/856 versus stock 687/856. These are repeated items. At high, v3 scored 387/488 versus v2 at 388/488. V3 reached 20/20 on Pi in each mode. Choose it for the Pi workload and test your own inputs. The server binds to 127.0.0.1 on port 10545. Run smoke and profile from a second terminal.

## Presets

| Preset | Quant | Context | Vision (`F16 mmproj`) | Use it for |
| --- | --- | ---: | --- | --- |
| `daily` (default) | `Q4_K_M` (`15.46 GiB`) | 131,072 | On | Daily Pi coding + abstention-hardened tool use + vision |
| `fast` | `Q4_K_M` (`15.46 GiB`) | 65,536 | Off | Fast low-thinking tool dispatch |
| `q8` | `Q8_0` (`26.68 GiB`) | 65,536 | Off | Near-lossless precision on 32 GB VRAM |

## Quick start

```sh
python -I -B recipe/sabi-noema-1.5/serve.py plan
python -I -B recipe/sabi-noema-1.5/serve.py fetch
python -I -B recipe/sabi-noema-1.5/serve.py start
python -I -B recipe/sabi-noema-1.5/serve.py smoke
python -I -B recipe/sabi-noema-1.5/serve.py profile
```

[Back to all recipes](../../README.md) · [Run offline launcher tests](test_serve.py)
