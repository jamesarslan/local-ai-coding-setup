# DeepSeek-V4.1-Flash-1214 on one RTX 5090 · Feasibility Audit

James Arslan · 19 December 2026 · Hardware-physics & community benchmark audit

This folder documents why **DeepSeek-V4.1-Flash-1214** (~748B total parameters: ~552B MoE backbone + ~196B Engram tables; ~8B active prefill / ~16B active decode) is **not** my recommended daily agent on a single **32 GB RTX 5090 + 64 GB RAM + NVMe** workstation, despite being runnable as an experimental setup.

## Why it stays experimental on 32 GB + 64 GB

| Constraint | DeepSeek-V4.1-Flash-1214 (~1.6 bpw) | NemoChonk-95B (`MXFP4_MOE`) | Muse-Glimmer-1.5-30B (`UD-Q4_K_XL`) |
| --- | --- | --- | --- |
| Total disk / download | ~180–240 GB | 53.4 GB (incl. BF16 vision) | 19.6 GB (incl. DFlash-2 + Q8 vision) |
| Active residency | Heavy RAM + NVMe Engram streaming | 30.6 GB VRAM + 46.4 GB RAM (0 SSD stream) | **21.8 GB VRAM** (100% GPU resident) |
| Quantization fidelity | Aggressive ~1.60 bpw | Native MXFP4 MoE + Q8_0 dense | Native INT4/NVFP4 QAT (`99.90%` match) |
| Single-stream decode | ~36–50 tok/s (specialized engines) | **70.9–74.7 tok/s** | **294.8 tok/s** (`low`) / **219.3 tok/s** (`high`) w/ DFlash-2 |
| Context budget (32 GB) | Tight (KV competes with resident dense layers) | 131K (`0.9 GiB` Q8_0 KV) | **131K–512K+** (`1.14 GiB` per 131K Q8_0 KV) |
| Stack complexity | Specialized engines (`basalt` / `project-maya`) | Standard `llama.cpp` | Standard `llama.cpp` |

## Community 2×2 benchmark snapshot (1× RTX 5090)

Reference community comparison across two ~1.6 bpw routed-expert packs (`peasantsmith/DeepSeek-V4.1-Flash-1214-Maya-GGUF` vs `tekosML/DeepSeek-V4.1-Flash-1214-EXL3-1.60bpw`) and two inference engines (`mw00/project-maya` v1.2.21 vs `jesdga95/basalt` `c35dbae8`) on a 12-task SWE-bench Pro HARD-51 pilot (`pilot_12`):

| Engine + Pack | Decode (`C=1`) | Prefill (`16K / 32K`) | PPL (lower = better) | HARD-51 `pilot_12` |
| --- | ---: | ---: | --- | ---: |
| Project Maya v1.2.21 + Maya-XS GGUF (1.61 bpw) | 36.85 tok/s | 2,375 tok/s (`17K`) | — | — |
| Project Maya v1.2.21 + tekosML EXL3 (1.58 bpw) | 36.05 tok/s | 828 tok/s (`17K`) | — | — |
| Basalt `c35dbae8` + Maya-XS GGUF | 43.6 tok/s | 1,936 / 2,594 tok/s | 3.7270 / 1.7198 | 7/12 (58.3%) |
| **Basalt `c35dbae8` + tekosML EXL3** | **50.1 tok/s** | 1,799 / 2,295 tok/s | 3.8848 / 1.7704 | **10/12 (83.3%)** |
| DeepSeek API (cloud reference) | — | — | — | 12/12 (100%; 47/51 full) |

- **Key takeaways:** Lower PPL did not predict coding pass rate (`tekosML` led `Maya-XS` 3–0 on paired items, exact McNemar `p = 0.25`, directional at `n = 12`). Even the strongest 1× 5090 configuration (**Basalt + tekosML EXL3**) loses ~17 pp to the unquantized API on `pilot_12` (`2` timeout fails / `4` timeouts total) while requiring hundreds of GB of SSD capacity, heavy RAM/NVMe streaming, and a fragile offload stack.
- **`AtomicChat/DeepSeek-V4.1-Flash-1214-Uncensored-DwarfStar-GGUF`:** Faces the exact same 748B physics ceiling on 32 GB VRAM + 64 GB RAM: fitting inside 64 GB host RAM forces aggressive sub-2-bpw quantization (`~1.6–2.0 bpw`), landing below the 50 tok/s sustained agentic target in standard GGUF runtimes without specialized Basalt EXL3 kernels.

## Recommendation

If you want to experiment with DeepSeek-V4.1-Flash-1214 on one RTX 5090 after freeing ~250 GB of NVMe space, start with **[jesdga95/basalt](https://github.com/jesdga95/basalt) + [tekosML/DeepSeek-V4.1-Flash-1214-EXL3-1.60bpw](https://huggingface.co/tekosML/DeepSeek-V4.1-Flash-1214-EXL3-1.60bpw)**. For daily local Pi coding and web-search agent workflows on 32 GB VRAM + 64 GB RAM, use **[Muse-Glimmer-1.5-30B](../muse-glimmer-1.5/README.md)** (100% GPU resident, `219–314 tok/s` with DFlash-2, native QAT, multimodal vision) or **[NemoChonk-Nano-95B](../nemochonk-95b/README.md)** (uncensored 95B MoE, `71–75 tok/s`, zero SSD streaming).

[Back to all recipes](../../README.md)
