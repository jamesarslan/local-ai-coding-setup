# Choosing a local agent on one RTX 5090

James Arslan · 19 December 2026 · Independent technical report · Revision 1

![Muse-Glimmer 1.5 30B with Pi-Agent v4 scored 411/488](cover.png)

**Abstract.** I evaluated five model families for a workstation that handles code, tools and general questions. On my eight-suite mix, Muse-Glimmer 1.5 30B with Pi-Agent v4 passed 411/488 (84.22%) at high effort. Stock passed 393 (80.53%). A paired comparison found 21 gains and three losses. Half of the net increase came from function calling. The adapter left the Pi coding score unchanged and lost a HumanEval+ case. I use high for daily work and reserve xhigh for questions where the extra deliberation may be valuable.

**Scope.** The evaluation ran locally on one RTX 5090 with 32 GB VRAM, 64 GB system RAM and Samsung 9100 NVMe storage. Training also used cloud A100s. All scores are counts on selected tasks. No cloud model ran this exact mix in this study. Comparisons with published full-suite results would conflate sampling, prompts and grading.

[Interactive article](https://jamesarslan.com/rtx-5090-local-agents) · [PDF](study.pdf) · [Recipes](../../README.md) · [Machine-readable results](results.json) · [Per-item outcomes](audit/items.csv)

## 1. The comparison

![Eight high-effort configurations on the same local task mix](board.png)

| Configuration | Passed | Pi | BFCL | W2C | IF | HE+ | GSM | MATH | GPQA |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Muse + v4 | 411 | 19 | 79 | 71 | 53 | 42 | 59 | 37 | 51 |
| Muse + v3 | 403 | 19 | 77 | 69 | 52 | 41 | 59 | 37 | 49 |
| Muse stock | 393 | 19 | 70 | 66 | 52 | 43 | 58 | 37 | 48 |
| NemoChonk 95B | 391 | 20 | 70 | 69 | 53 | 38 | 58 | 36 | 47 |
| Qwen4 + v5 | 391 | 20 | 78 | 70 | 46 | 41 | 58 | 35 | 43 |
| Sabi + v2 | 388 | 19 | 73 | 77 | 45 | 39 | 58 | 35 | 42 |
| Sabi + v3 | 387 | 20 | 76 | 73 | 48 | 41 | 58 | 32 | 39 |
| Inkling | 367 | 20 | 62 | 61 | 52 | 41 | 59 | 36 | 36 |
| Items | 488 | 20 | 90 | 108 | 60 | 50 | 60 | 40 | 60 |

The table shows passes. Columns cover Pi 1.10.0 Hard, BFCL v3, When2Call, IFEval Strict, HumanEval+, GSM8K, MATH-500 and GPQA-Diamond. One item carries one vote. When2Call therefore contributes more than five times the weight of Pi. Six HumanEval+ harness failures hit Linux argument-length limits. Counting all 50 keeps the planned denominator. On executable cases alone stock passed 43/44 and v4 passed 42/44.

The evaluation protocol specifies temperature 0 and seed 42. Each row represents a whole configuration, including its quantization and template. Use the paired stock comparison to study the adapter. The larger [Qwen4 BFCL run](../qwen4-pi-v5/README.md) and [Inkling HARD-51](../hard51-max/README.md) address different questions.

## 2. Where the gain came from

![Every gain and loss by suite](paired.png)

| Paired comparison | Stock | v4 | Won / lost | Change in pp | 95% interval | Exact p | Holm p |
|---|---:|---:|---:|---:|---:|---:|---:|
| High | 393/488 | 411/488 | 21 / 3 | +3.69 | +1.84 to +5.74 | .000277 | .00333 |
| Low | 344/428 | 359/428 | 19 / 4 | +3.50 | +1.40 to +5.61 | .00260 | .0286 |
| BFCL high | 70/90 | 79/90 | 9 / 0 | +10.00 | +4.44 to +16.67 | .00391 | .0391 |

Let W be newly correct items and L newly incorrect ones. The change is 100(W − L)/N percentage points. The two-sided exact McNemar p-value is min(1, 2 × Pr[X ≤ min(W,L)]) for X distributed as Binomial(W + L, ½). I applied Holm’s step-down correction across the [12 reported comparisons](paired.csv). Intervals are the recorded paired estimates. The verifier recomputes tests and checks interval bounds.

Low omits GPQA. Adding low and high gives 770/916 vs 737/916 (+40/−7). Tasks recur, so this is a descriptive sum. Training seeds were combined into one adapter. These p-values describe items on a reused development set and cannot account for selection over many experiments or establish generalization.

## 3. Training the tool decision

**Working hypothesis.** A model can understand a request and still route it incorrectly. A tool call with missing arguments should often become a clarifying question. An independent second call should survive the end of the first call. I optimized these decisions on model-generated trajectories and masked the internal reasoning channel during the v4 update.

**Dual-Gate OC-MC-DPOP.** For a call, the competitor is the user response token. For a non-call, it is the log-sum-exp of competing logits excluding the user and self routes. The extra commentary term also penalizes a small margin over the commentary route. The training code uses the following gate loss, with [x]₊ = max(0, x).

`Lgate = −log σ(2.5(dc − dr)) + 2.5[−dc]₊ + 0.40[2.8 − m]₊ + λ[3 − mc]₊`

Here dc and dr are chosen and rival log-probability shifts relative to the frozen model, clipped to [−4,4] and [−0.5,4]. The margins m and mc compare the chosen log probability with the rival and commentary. The final term applies on complement examples. The full update also uses token cross-entropy, a sampled KL penalty and end-of-message supervision at call boundaries.

**Release construction.** I compressed the average update from three training seeds using QR decomposition and SVD. The deployed LoRA targets 416 text modules, rank 16 and alpha 32. The 832 BF16 factor tensors match the F16 GGUF payloads after casting. The unmerged [Muse LoRA](https://huggingface.co/jamesarslan/Muse-Glimmer-1.5-30B-Pi-Agent-LoRA) runs on UD-Q4_K_XL. The [Mac GGUF](https://huggingface.co/jamesarslan/Muse-Glimmer-1.5-30B-Pi-Agent-GGUF) merges before Q4_K_M quantization.

**Why I stopped Wave 5.** Unmasking 192 STaR traces produced a tempting 20/20 on Pi. The three-suite gate gave 164/218 versus v4’s 169/218. BFCL fell from 79 to 73 and When2Call stayed at 71. A blend reached 166. The pure candidate took 1,215.4 s versus 825.3 s for the blend. Neither advanced to the full evaluation. These are partial runs.

**Sabi-Noema.** The [v3 adapter](https://huggingface.co/jamesarslan/sabi-noema-1.5-Pi-Agent-LoRA) reached 352/428 at off and 346/428 at low. Stock scored 347 and 340. Across both modes v3 gained 32 and lost 21. Pi passed 20/20 at each of off, low and high. At high, v3 finished one behind v2 overall, 387 vs 388. That is a workload choice, with no demonstrated general advantage.

## 4. Throughput and operating points

![Aggregate output tokens divided by elapsed time](speed.png)

**RTX 5090.** The [daily recipe](../../recipe/muse-glimmer-1.5/README.md) uses llama.cpp, DFlash-2, Q8 vision, Q8 KV and 131,072 context tokens. One slot occupied about 21.5 GiB. Four slots shared the context at about 21.8 GiB. Mean single-slot decode was 307.6 tok/s at low and 237.8 at high. The chart includes prompt time and other latency. Each effort had four single-slot checks and eight four-slot checks. All 24 passed. These small batches characterize this workload only.

**Extra effort.** At xhigh, one slot with a 24K output cap scored 406/488, five fewer than high. GPQA rose from 51 to 53 of 60. The three v4 modes recorded zero malformed flags across 1,404 attempts. Many tasks involve no tools. A separate live Pi check recorded 25 tool calls, three automatic compactions and five passing tests in 110.9 seconds.

**M3 Max 48 GB.** The [Metal recipe](../../recipe/muse-glimmer-1.5/mac.md) uses a 15.77 GiB standalone model and a BF16 projector. Across four repeated probes per configuration it passed 20/20. Median single-slot decode was 34.7, 27.2 and 20.4 tok/s at low, high and xhigh. The two-slot run delivered 15.2 and 18.4 aggregate tok/s at low and high. The merged file needs its own full accuracy evaluation.

## 5. Audit and follow-up

**Recount the data.** From the repository root run `python -I -B verify.py`. In [items.csv](audit/items.csv), the item key is the first 16 hexadecimal characters of SHA-256 over suite, a vertical bar and source ID. This preserves pairing without copying benchmark prompts, responses or private file paths. [Speed records](audit/speed.json) include per-probe times. [Results JSON](results.json) retains the run summaries, the Wave 5 gate and the original six-row comparison. The table here adds Muse v3 and Sabi v3 from the saved item logs.

**Limits.** Offline verification checks recorded outcomes. It cannot independently regrade the underlying answers. Some probes repeat the same roles. One deterministic evaluation per released configuration cannot measure run-to-run variance. No independent contamination audit was performed. In particular, the differences on a small GPQA slice should not be used to rank against frontier systems.

**Next experiment.** Freeze v4 and the prompt template first. Test fresh repositories with repeated decoding seeds and compare successful repairs per minute alongside correctness. Run the same tasks on the merged Metal build and the RTX runtime adapter. Keep infrastructure failures in a separate ledger before looking at which candidate wins.

**Citation.** James Arslan (2026). Choosing a local agent on one RTX 5090. Independent technical report, revision 1. [Permanent study page](https://jamesarslan.com/rtx-5090-local-agents).
