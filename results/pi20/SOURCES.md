# Published comparison data for the fixed pilot IDs

The local [score table](scores.json) contains six preselected tasks per suite. Join on the exact suite and task ID. Divide passed by attempts for each model and task. Average those fractions over the same tasks. A five-trial average differs from success on any of five attempts. Differences in agents, budgets and environments limit attribution to a model. These subsets cannot establish a full leaderboard result.

## SWE-bench Verified

The [SWE-bench experiments repository](https://github.com/SWE-bench/experiments) identifies the mini-SWE-agent v2.0.0 runs by submission directory and adjacent metadata. Each pinned file contains the same 500 instance IDs with one Boolean resolved flag per ID. Only the six selected flags are retained.

## Terminal-Bench 2.0

Both submissions use [Terminus 2](https://www.tbench.ai/terminus). Match trial names to the [official 89 task directories](https://github.com/harbor-framework/terminal-bench-2/tree/2fd12b88aafdd04a52c298e3940bcb189f9766d6) by removing the final double underscore and trial suffix. Use only explicit rewards. The two Opus jobs record 89 of 89 and 352 of 356 planned rewards. Codex records 440 of 445. All six selected IDs have five rewards per model. Exception lists overlap the reward lists and are never added.

## Pinned downloads


- [swe-bench-verified / Claude Sonnet 4.5 (high)](https://raw.githubusercontent.com/SWE-bench/experiments/40f164d5b8f1d249bf95a6df8b74b577fd8e519d/evaluation/verified/20260217_mini-v2.0.0_claude-4-5-sonnet-high/per_instance_details.json) · SHA-256 `c7f61049937deafa6327e0d5f17c0baf482751388530530bb9f5d53ce0fbf7cc`
- [swe-bench-verified / Claude Opus 4.6](https://raw.githubusercontent.com/SWE-bench/experiments/40f164d5b8f1d249bf95a6df8b74b577fd8e519d/evaluation/verified/20260217_mini-v2.0.0_claude-4-6-opus/per_instance_details.json) · SHA-256 `c669276c9b7c23ffe967df0d7cc9f1f6406001ae02095761ddb2ac067103430d`
- [swe-bench-verified / GPT-5.2 (high)](https://raw.githubusercontent.com/SWE-bench/experiments/40f164d5b8f1d249bf95a6df8b74b577fd8e519d/evaluation/verified/20260217_mini-v2.0.0_gpt-5-2-high/per_instance_details.json) · SHA-256 `8bac088fcc87374906a207a3cf93e25df715546ace895b3a588cc075f6353fd1`
- [swe-bench-verified / GPT-5 mini](https://raw.githubusercontent.com/SWE-bench/experiments/40f164d5b8f1d249bf95a6df8b74b577fd8e519d/evaluation/verified/20260217_mini-v2.0.0_gpt-5-mini/per_instance_details.json) · SHA-256 `b98b3f03cf9fbcf0eaa878ccde6d34a72483149ceb04559c90fd52277cb9d1ae`
- [terminal-bench-2.0 / Claude Opus 4.6 / 2026-02-05__16-08-28](https://huggingface.co/datasets/harborframework/terminal-bench-2-leaderboard/resolve/572b2614be2c0cb2527e14f5b1e4026f1072e6c1/submissions/terminal-bench/2.0/Terminus2__Claude-Opus-4.6/2026-02-05__16-08-28/result.json) · SHA-256 `0beb0404c4295df3f6ed032fe23a85f78049a46dede813af1c1d9a604e370dea`
- [terminal-bench-2.0 / Claude Opus 4.6 / 2026-02-05__17-41-47](https://huggingface.co/datasets/harborframework/terminal-bench-2-leaderboard/resolve/572b2614be2c0cb2527e14f5b1e4026f1072e6c1/submissions/terminal-bench/2.0/Terminus2__Claude-Opus-4.6/2026-02-05__17-41-47/result.json) · SHA-256 `075bb766cae965c752948687e7d92115a69449974c493154e62a216da5108e46`
- [terminal-bench-2.0 / GPT-5.3 Codex / terminus-gpt-5.3-codex-5x](https://huggingface.co/datasets/harborframework/terminal-bench-2-leaderboard/resolve/572b2614be2c0cb2527e14f5b1e4026f1072e6c1/submissions/terminal-bench/2.0/Terminus2__GPT-5.3-Codex/terminus-gpt-5.3-codex-5x/result.json) · SHA-256 `505c652dba22018b25fa2aa9b11120b34d7918f0c721a93312333cb03b4ae618`