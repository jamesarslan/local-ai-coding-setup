# NemoChonk-Nano-95B-A7B-Uncensored (`MXFP4_MOE`) on one RTX 5090

Use Pi 1.10.0 (with online `web_search` or offline coding) against **AtomicChat/NemoChonk-Nano-95B-A7B-Uncensored-GGUF** (`MXFP4_MOE`, `49.71 GiB` native FP4 experts + Q8_0 dense/attention) on a single **32 GB RTX 5090 + 64 GB RAM** with **zero SSD streaming**.

- **Measured decode speed (`high` reasoning):** **70.9 – 74.7 tok/s** single-stream (`128.0` agg tok/s at `-np 4`) using `llama.cpp` dynamic GPU LRU MoE caching (`-cmoe --moe-cache-mib 23500 --moe-cache-cpu-share 0.15`).
- **Measured footprint:** `30.6 / 32.6 GiB` VRAM + `46.4 GiB` host RAM, `0` NVMe expert paging. Context is ultra-cheap (Gated DeltaProduct + sparse attention: `131K` Q8_0 KV ≈ `0.9 GiB`).
- **Measured 8-suite official score (`high`, `N = 488`, `0` malformed):** **391/488 (80.12%)** — `Pi110 100.0%`, `BFCL 77.8%`, `When2Call 63.9%`, **`IFEval 88.3% (#1)`**, `HumanEval+ 76.0%`, `GSM8K 96.7%`, `MATH-500 90.0%`, `GPQA-Diamond 78.3% (47/60)`.

## 1. Choose a preset

| Preset | Context | GPU MoE LRU Cache | Vision (`BF16 mmproj`) | Use it for |
| --- | ---: | ---: | --- | --- |
| `daily` (default) | 131,072 | `23,500 MiB` | Off | Maximum decode speed (`71–75 tok/s`) + long Pi coding & web-search sessions |
| `vision` | 131,072 | `20,500 MiB` | On (`3.14 GiB`) | Multimodal screenshots / UI debugging + coding |
| `compact` | 65,536 | `24,500 MiB` | Off | Tightest MoE cache hit rate on shorter tasks |

## 2. Fetch, verify, start, and smoke-test

Requires `llama.cpp` built with CUDA SM120 and `-cmoe` GPU MoE LRU cache support (`commit 1e64a02` or newer). Allow **~54 GB disk** (`~57 GB` with vision).

```sh
python -I -B recipe/nemochonk-95b/serve.py plan
python -I -B recipe/nemochonk-95b/serve.py fetch
python -I -B recipe/nemochonk-95b/serve.py start
```

In a second terminal:

```sh
python -I -B recipe/nemochonk-95b/serve.py smoke
python -I -B recipe/nemochonk-95b/serve.py profile
```

Point Pi at the created profile (`PI_CODING_AGENT_DIR`) and run with `--thinking high` (port `10548`, model `nemochonk-llama/nemochonk-95b-a7b`). Because the included [nemochonk-pi.jinja](nemochonk-pi.jinja) template enables native `<|tool_call|>` parsing alongside `reasoning_effort`, online Pi extensions such as `@bytetrue/pi-web-search` work out of the box.

[Back to all recipes](../../README.md) · [Run offline launcher tests](test_serve.py)
