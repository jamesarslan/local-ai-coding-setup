# One RTX 5090 on SWE-bench Pro V2 HARD-51

James Arslan · 12 December 2026

**34/51 tasks solved locally (66.67%).** [Scale’s HARD leaderboard](https://labs.scale.com/leaderboard/swe_bench_pro_public_v2?tab=hard) reports 70.59% for Claude Sonnet 5.5 with mini-SWE-agent at xhigh. On a 51-task set that corresponds to 36 solves. My local run at medium effort finished two tasks behind, a gap of 3.92 percentage points.

![Independent RTX 5090 run and published commercial results](01-5090-vs-cloud.png)

## What I ran

I ran only the local Inkling row. I used the original Inkling-2-Mini with [Harness Hub’s Pi adapter](https://huggingface.co/harness-hub/Inkling-2-Mini-pi-adapted), one RTX 5090, DUNNO 1.0.0 Minimal and mini-SWE-agent 2.4.6. I used medium reasoning, temperature 1, seed 113 and a 60-second timeout for each shell command. The first run and its grading took 3h 33m 51s with up to two concurrent agents. Setup and later dependency checks are separate.

Each task received one attempt. Applying the captured patches in fresh containers gave 31 passes. After I staged missing dependencies and checked the reference and empty baselines again, the unchanged patches for 22, 24 and 51 also passed. Sixteen patches failed. Task 28 received zero credit because its empty baseline still requested an online module list. All 51 task IDs remain in the denominator.

![Individual outcomes and cache rechecks](02-fresh-replay.png)

[Per-task evidence and methodology](evidence/README.md) · [Local task table](evidence/tasks.csv) · [Plan recorded before the run](evidence/PROTOCOL.md) · [Official task set](https://github.com/scaleapi/SWE-bench_Pro-os/tree/66f92766bba642462d4bbe5479e83f91f9211862/v2)

## Sources and selection

The first chart includes every Anthropic and Google result listed under mini-SWE-agent on the [Scale HARD tab](https://labs.scale.com/leaderboard/swe_bench_pro_public_v2?tab=hard) when checked on 12 December 2026. All four models had a commercial API listing. These links establish availability. The benchmark scores come from Scale.

- [Gemini 4 Argon](https://openrouter.ai/google/gemini-4-argon) · high · 92.16%
- [Claude Sonnet 5.5](https://openrouter.ai/anthropic/claude-sonnet-5.5) · xhigh · 70.59%
- [Gemini 3.8 Flash](https://openrouter.ai/google/gemini-3.8-flash) · high · 58.80%
- [Claude Haiku 5.5](https://openrouter.ai/anthropic/claude-haiku-5.5) · high · 52.94%

The shared agent name makes this a useful comparison. The inference settings, limits, execution environments and grading conditions differ. Scale allows the verifier to download dependencies. I ran it offline with staged caches when necessary. Only my own local run was under my control. These figures do not establish parity, an engine-specific gain or performance on the full 642-task suite.

## DUNNO versions

My run was on **1.0.0**. The [1.0.1 release note](https://github.com/lotar/dunno-engine/releases/tag/v1.0.1) gives a separate 32/39 result at a 60-second command timeout for a subset. That subset is omitted from the 51-task chart. [DUNNO’s author](https://github.com/lotar/dunno-engine/blob/v1.0.1/BENCHMARKS.md#4-swe-bench-pro-v2-hard-51-authoritative-fresh-sandbox-patchreplayagent) reports 39/51 using the Derisked checkpoint, max reasoning, a 300-second timeout and an RTX PRO 6000. My run used a different checkpoint and budget.

## Full leaderboard context

The third chart includes all 18 published entries plus my independent result, sorted by point estimate. It shows the agent and reasoning setting for each row. This is a snapshot, not an official ranking for the local deployment. Scale uses different caps for some models. The [comparison table](scores.csv) preserves the precision of the displayed percentages, including the additional ±13.01 shown for Haiku 5.5. I have no paired commercial trajectories or repeated HARD-51 runs for estimating a reliable gap.

![All published entries plus the local measurement](03-full-context.png)
