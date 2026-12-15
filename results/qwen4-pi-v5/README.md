# Qwen4 Pi-Agent v5.0 on one RTX 5090

James Arslan · 15 December 2026 · Independent local evaluation

I tested 22 adapters across five training rounds. The rank-8 LoRA I released takes **25.87 MiB**, about a quarter of v4’s 103.39 MiB. On the same 1,820 BFCL v3 tool-use cases, it cut the base model’s errors from **443 to 203**.

[Run it locally](../../recipe/qwen4/README.md) · [Interactive study](https://jamesarslan.com/qwen4-pi-agent) · [Pinned v5.0 release](https://huggingface.co/jamesarslan/Qwen4-35B-A3B-Pi-Agent-LoRA/tree/7dd76ade63c4ddfab6c46a54b120afe3379ca4bf) · [Paired CSV](paired.csv) · [Full results](results.json)

## Which decisions changed?

I compared the [Qwen4-35B-A3B UD-IQ4_XS base](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF/tree/3260a77d6f04ad2a5b227b1915b6a1d148140fad) on its own (stock), with [v4.0](https://huggingface.co/jamesarslan/Qwen4-35B-A3B-Pi-Agent-LoRA/tree/8c7bd7f57076db42e5ad9b14f41d3978f774b081) and with v5.0. All three used `llama.cpp b13043` and one 32 GB RTX 5090. The agent runs used Pi 1.8.0.

| BFCL v3 · seven splits | Correct | Cases v5 fixed | Cases v5 lost | Net gain for v5 |
| --- | ---: | ---: | ---: | ---: |
| Stock | 1,377 | 276 | 36 | +240 |
| v4.0 | 1,599 | 32 | 14 | +18 |
| v5.0 | **1,617 (88.85%)** | — | — | — |

The gain over stock was **13.19 percentage points** (95% paired bootstrap interval +11.43 to +15.00). The smaller lead over v4 was 0.99 points. Its exact two-sided McNemar p-value went from 0.01135 to 0.1816 after Holm correction.

![One measure from each of 11 suites. v5 leads on BFCL and Pi20. Stock leads on Aider Polyglot and v4 leads on the internal tool controls.](qwen4-pi-v5-evidence-en.png)

The [16 measures](paired.csv) overlap. Pi20, for example, covers 20 tasks at three seeds. **56/60** v5 patches passed the tests and **53/60** also finished normally within the deadline. The two rows describe the same 60 runs.

I applied Holm correction separately to the 16 comparisons against each baseline. Seven differences against stock cleared the 0.05 threshold, including the internal tool controls. None against v4 did. On those controls, v5 scored 44/48 against v4’s 48/48. On a 20-issue SWE-bench Verified subset, v5 resolved 14 against 15 for both baselines.

## How long did the work take?

On Aider Polyglot, v5 finished **114/118** tasks cleanly in **30 minutes 39 seconds less** than v4, which finished 112. Stock still led with 116 and the shortest total time. Pi20 and the SWE-bench subset both took longer with v5 than with v4.

![Compared with v4, v5 took 46.1% less time on bfcl-pi and 39.3% less on Polyglot, but 19.8% more on Pi20 and 29.6% more on SWE-bench Verified 20.](qwen4-pi-v5-efficiency-en.png)

In a separate decoding test with 60 prefixes, v5 generated **268.0 tokens per second**. That is 3.8% ahead of v4 with both models drafting up to five tokens at a time (MTP-5). The 25.5% increase over v4’s default also includes changing the draft limit from three to five.

## Verify the published numbers offline

From the repository root, run this with Python 3.11 or newer.

```sh
python -I -B results/qwen4-pi-v5/verify.py
```

The [verifier](verify.py) checks [file hashes](SHA256SUMS), compares the CSV with the JSON, reconstructs the paired counts and recalculates the exact and adjusted p-values. The JSON includes both sets of adjusted values. The CSV rounds p-values to four significant figures and includes the adjusted column for stock only.

The verifier checks bounds on the published 95% intervals. Replaying the original 10,000 bootstrap resamples or rerunning the agents is outside this check. This directory contains aggregate results and two English figures. The image catalog in the JSON also references other formats and languages on the website.
