# How I chose a local coding setup

[Current guide](../README.md) · [Inkling server](../recipe/README.md) · [Qwen4 server](../recipe/qwen4/README.md) · [Pi20 data](../results/pi20/README.md) · [HARD-51 Medium](../results/hard51/README.md) · [HARD-51 Max](../results/hard51-max/README.md)

I started with a practical question. If I point my editor and terminal at a single 5090, which configuration will finish coding jobs reliably? Changing the inference engine, the checkpoint and the agent together makes that question hard to answer. I started with six Inkling comparisons. A separate Qwen4 experiment looked at how the agent chooses a tool.

## 1. Start with a task the model can actually fail

My [April experiments](../archive/README.md) measured Qwen and Gemma throughput, context memory and tool behavior. A faster decoder helps, but a coding session also spends time reading files, running commands and recovering from failed edits.

I built [Pi20](https://github.com/jamesarslan/pi20-bench) around 20 small synthetic repositories. Each task gives Pi a prompt and visible tests. A second test group is added after Pi stops. The [public runner](https://github.com/jamesarslan/pi20-bench/blob/b8314412775d5c748f1f709f6d5d77b47a5f9e1b/pi20.py) reports both groups and the process exit. The tool budget was read, Bash, edit and write. No custom skills, MCP or private instructions ran in the benchmark.

An early result illustrates why that matters. Two Rust ledger implementations passed the visible test. One released the lock on each account before reading the next, so a transfer could occur during a balance snapshot. A stronger test caught it. Replaying a fixed program tests that program. It cannot establish how often a model will generate the same bug.

## 2. Compare the same model across releases

The [earlier comparison with Sonnet](https://github.com/jamesarslan/pi20-bench/tree/b8314412775d5c748f1f709f6d5d77b47a5f9e1b/reports/2026-12-12) used the **Derisked** weights. One Pi20 run on DUNNO 1.0.0 solved 20/20 in 442.70 seconds. Version 1.0.1 solved 19/20 in 482.97 seconds. The miss was the Rust ledger. The two versions used different precision defaults, so this is a reason to run a controlled regression test.

Claude Sonnet 5.5 solved 19/20 on first attempts. My local filter interrupted its redaction task. Sonnet passed a fresh retry. Including that interruption and retry, Pi ran for 266.07 seconds. That is the only direct Sonnet comparison here. For HARD-51 I used Scale’s published figure.

## 3. Test the value of training

I changed to the original Thinking Machines model for adapter work. My experimental Fusion LoRA used 140 authored examples, 140 updates, training seed 42, rank 32 and alpha 64. I trained attention and loop-controller projections while keeping the mixed-precision experts and routers frozen. I compared it against the original and a community control, [Harness Hub’s Pi adaptation](https://huggingface.co/harness-hub/Inkling-2-Mini-pi-adapted).

Before the sweep I [wrote down a release rule](../results/pi20/PI_PROTOCOL.md). I wanted a reliable increase in clean solves or at least 10% lower matched token use with evidence of a saving and no reduction in solves or extra timeouts. I rotated checkpoint order across inference seeds 113, 227 and 349. Each checkpoint saw all 20 tasks at each seed.

![Pi outcomes and recorded tokens for each of the nine runs](../results/pi20/assets/pi-seed-outcomes.png)

Fusion saved 9.8% of recorded output tokens on 55 attempts it solved in common with the original. It solved one fewer task overall and timed out once more. Against Harness Hub it used 6.5% more tokens on their shared solves. I kept Fusion private. [Recompute the paired comparison](../results/pi20/paired.py) from the [attempt table](../results/pi20/pi.csv).

The selected Harness Hub adapter is a separate rank-32 LoRA. [The merge](../recipe/checkpoint.py) reads the original shard, updates 96 BF16 attention matrices and copies the other bytes. I checked the reconstructed shard against the file on the desktop byte for byte. Its 19,526,019,168 bytes include the unchanged packed experts. There is no second adapter to attach when starting the server.

## 4. Test the whole serving stack

I started with [six tasks per configuration](../results/pi20/runtimes.csv) across DUNNO, SGLang, vLLM, llama.cpp and Strata. The vLLM original profile disconnected in two starts, so I left that comparison unscored. Different tokenization, draft models, quantization, timeouts and context limits all influence these session measurements.

After a promising SGLang DSpark run, I compared the two daily options on the same Harness Hub weights at all three seeds. [Across 58 shared clean solves](../results/pi20/daily.csv), SGLang with DSpark needed 703.76 seconds and DUNNO needed 1,077.62 seconds. SGLang also timed out twice. The tested SGLang profile had a 32K window. I chose DUNNO with DFlash2, the larger configured window and 60/60 clean attempts. The study did not measure long-context accuracy.

![Paired deployment results on the daily checkpoint](../results/pi20/assets/daily.png)

Results for the smaller [SWE-bench Verified and Terminal-Bench 2.0 pilots](../results/pi20/external.csv) were mixed. On the six preselected Verified tasks, Harness Hub and original each solved two. On the six Terminal-Bench tasks, Harness Hub solved four and original solved five. Those small samples are another reason to limit the claim to the specific deployment and test set.

## 5. Move to a public benchmark

I froze the [HARD-51 plan](../results/hard51/evidence/PROTOCOL.md) after choosing the daily setup on Pi20. I used the 51 official IDs with mini-SWE-agent 2.4.6, one attempt per ID, a 60-second shell limit and up to 50 minutes of agent work. The server used DUNNO 1.0.0. The prompt template came from the pinned 1.0.1 checkout described in the [runner guide](../benchmark/README.md).

The agent ran offline. Each patch was captured before grading and applied in a fresh container. I kept the original live and fresh grades, separately checked the reference and empty baselines, and only staged dependencies for fresh graders. The original 31 passes became **34/51** after the unchanged patches for two Go tasks and the Node.js task passed. [All 51 outcomes and observations](../results/hard51/evidence/README.md) include the 16 failures and the unresolved case.

### Two details worth sharing with DUNNO maintainers

The [DUNNO report](https://github.com/lotar/dunno-engine/blob/v1.0.1/BENCHMARKS.md#4-swe-bench-pro-v2-hard-51-authoritative-fresh-sandbox-patchreplayagent) identifies two tasks affected by missing Go modules offline. I saw the same problem. The [official protocol](https://github.com/scaleapi/SWE-bench_Pro-os/blob/66f92766bba642462d4bbe5479e83f91f9211862/v2/README.md#the-locked-protocol) allows verifier access to dependencies.

| Task | Reference check with staged dependencies | My saved prediction |
| --- | --- | --- |
| 18 · Flipt `c188284f` | 6/6. The reference required the ECR service module at v1.27.4. I also staged the v1.29.0 requested by the prediction. | The empty baseline lacked the dependency declaration. My patch failed on missing authentication symbols. One of six required tests ran and passed. |
| 28 · Teleport `7744f72c` | 1/1 after staging netlink v1.6.0 and its dependencies. The empty baseline still wanted the online version list. | A separate diagnostic replay hit a Go type mismatch. I marked this case unresolved and gave it zero credit. |

Those checks concern my saved patches only. I kept both IDs in the denominator. The next comparison I would trust is the same weights, same prompt, same time limits, same cache flags and multiple seeds across releases, with fresh grading on every patch.

## 6. Run every task again on the 1.0.2 setup

I wanted to know what a complete run could do on the 5090 with the [new Max recipe](../benchmark/max-1.0.2/README.md). A separate experiment on earlier misses had already informed my choice of settings. I froze the [new plan](../results/hard51-max/PROTOCOL.md) and generated a new patch for every ID. No earlier patch entered this score.

**40/51 passed.** Seven earlier failures now passed. One earlier success, Open Library task 36, passed only four of eight checks this time. The 37 initial passes already exceeded the earlier 31. In both runs, staging the same offline dependencies recovered tasks 22, 24 and 51. The [nine dependency manifests](../benchmark/recheck-manifests.json) let readers check the cache identities against both sets of records.

Windows Update interrupted tasks 38 and 39 before patch capture. I retained the earlier 37 grades, recorded both partial starts and resumed with the same image and settings. Both restarted tasks failed. Counting the interruptions as first-start failures leaves the result unchanged.

The Max run used 3,467,629 output tokens for graded attempts, 74.2% more than the earlier setup. Aggregate agent time increased by 59.7%. Derisked, the new engine, prompt, command handling, precision settings and timeout also changed. I would use this configuration for difficult repository work and keep medium for short interactive sessions. Isolating the benefit of reasoning effort would require matching the other settings and repeating the comparison across seeds.

[Every task and control](../results/hard51-max/README.md) · [Changes by task](../results/hard51-max/02-task-changes.png) · [First and final grades](../results/hard51-max/tasks.csv)

## 7. Check whether a tool decision changes the outcome

I trained a LoRA for Qwen4-35B-A3B and compared it with the same base weights and my v4 adapter. In the [Pi-Agent v5.0 study](../results/qwen4-pi-v5/README.md), I looked at three different points in an agent session.

* **Choosing an action.** On the same 1,820 BFCL v3 cases, v5.0 got 240 more right than stock Qwen4. On When2Call with reasoning enabled, v4 and v5 scored 189/216 each. Grouping each request with two variants revealed a difference. Across 72 groups, v5 chose all three first actions correctly in 50 groups and v4 did so in 48.
* **Finishing a task.** Of 60 Pi20 attempts with v5, 56 patches passed the tests and 53 runs also finished normally within the deadline. None of those 60 runs, the 118 Polyglot runs or the 25 multi-turn bfcl-pi runs exceeded 40 tool calls. The loop check covers those 203 runs only.
* **Time spent.** On Polyglot, v5 finished 30 minutes and 39 seconds sooner than v4. On Pi20 it took about 20% longer. I would measure time to a passing result alongside tokens per second.

The Inkling development sweep and the Qwen4 agent study used different seeds and serving stacks. The 20 SWE-bench Verified issues in the Qwen4 study also differ from the 51 SWE-bench Pro V2 tasks above. For a direct model comparison I would first match the tasks, agent, tools, seeds, time limits and grading rules.
