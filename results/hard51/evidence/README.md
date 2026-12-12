# One RTX 5090 on SWE-bench Pro V2 HARD-51

James Arslan · 12 December 2026 · Independent local evaluation

**34/51 confirmed solves (66.7%)** with Inkling-2-Mini and the [Harness Hub Pi adapter](https://huggingface.co/harness-hub/Inkling-2-Mini-pi-adapted) on DUNNO 1.0.0 Minimal. [Scale reports 70.59% for Claude Sonnet 5.5](https://labs.scale.com/leaderboard/swe_bench_pro_public_v2?tab=hard), equivalent to 36/51. The two runs used different settings.

Of the 51 patches, 16 failed and 1 had an unresolved grading issue. All 51 count toward the score. Even if the unresolved task passed, the total would reach only 35/51 (68.6%).

![Fresh replay by task, with external results below](hard51.png)

## How to read the comparison

| Source | Model | Inference settings | Solved |
| --- | --- | --- | --- |
| This run | Inkling-2-Mini with Harness Hub | RTX 5090, medium, 60 s per command | 34/51 (66.67%) |
| [Scale leaderboard](https://labs.scale.com/leaderboard/swe_bench_pro_public_v2?tab=hard) | Claude Sonnet 5.5 | mini-SWE-agent, xhigh | 36/51 (70.59%) |
| [DUNNO author](https://github.com/lotar/dunno-engine/blob/v1.0.1/BENCHMARKS.md#4-swe-bench-pro-v2-hard-51-authoritative-fresh-sandbox-patchreplayagent) | Inkling-2-Mini-Derisked | RTX PRO 6000, max, 300 s per command | 39/51 (76.47%) |

All three totals refer to the public HARD-51 task set. I converted Scale’s published Sonnet percentage to the equivalent count. DUNNO’s author reported the third result. I did not call Sonnet on these tasks or run the author's 96 GB GPU configuration. I used the local setup selected on a separate development suite. The checkpoint, reasoning budget, serving settings and available commands can all affect scores. A single run cannot establish an engine effect, statistical equivalence or general model superiority.

[Pi20](https://github.com/jamesarslan/pi20-bench) is a separate synthetic coding suite. The earlier Pi20 comparison used the Derisked checkpoint, Pi 1.8.0 and different tasks. The local HARD-51 model uses the community adapter on original Inkling-2-Mini. The server alias says Derisked across deployments, so I checked the actual mounted file and recorded its hash.

## Results by repository

| Repository | Tasks | Solved | Failed | Unresolved |
| --- | ---: | ---: | ---: | ---: |
| NodeBB/NodeBB | 1 | 0 | 1 | 0 |
| ansible/ansible | 8 | 4 | 4 | 0 |
| element-hq/element-web | 4 | 4 | 0 | 0 |
| flipt-io/flipt | 7 | 4 | 3 | 0 |
| future-architect/vuls | 4 | 3 | 1 | 0 |
| gravitational/teleport | 6 | 5 | 0 | 1 |
| internetarchive/openlibrary | 8 | 4 | 4 | 0 |
| navidrome/navidrome | 3 | 2 | 1 | 0 |
| protonmail/webclients | 5 | 4 | 1 | 0 |
| qutebrowser/qutebrowser | 4 | 3 | 1 | 0 |
| tutao/tutanota | 1 | 1 | 0 | 0 |

See [tasks.csv](tasks.csv) for every official ID in manifest order, final outcome, original grades, test counts, model exit, timing, tools, tokens and checksums. The denominator remains 51. A row is one task even if it has hundreds of tests. Missing a required test can fail the task.

## Method and time

- [Scale V2 inputs](https://github.com/scaleapi/SWE-bench_Pro-os/tree/66f92766bba642462d4bbe5479e83f91f9211862/v2) at revision 66f92766bba642462d4bbe5479e83f91f9211862. The runner verified all 51 task packages and pinned Linux AMD64 Docker image digests.
- One local RTX 5090, DUNNO Engine 1.0.0 Minimal with DFlash2, medium effort, temperature 1 and seed 113. One trajectory per ID. No resampling. Up to two concurrent agents.
- mini-SWE-agent 2.4.6 DefaultAgent, DUNNO mini_local.yaml prompt and observation format, standard Bash tool and local chat transport. Up to 32,768 generated tokens per call, no step cap, 60 seconds per command, soft stop at 2,940 seconds and 3,000 seconds per agent. Each task container had one CPU and 4 GiB of RAM with networking disabled.
- I captured the diff before grading, including changes in new files. I used Scale's patch replay shell command to apply the saved diff to a new container with the same digest, then ran the unchanged verifier. The live agent container was graded separately. This was an independent local run, outside the official leaderboard submission process.
- Elapsed time from launch to the original grading finish was **3h 33m 51s**. This includes concurrent agent work and original grading. It excludes prior setup and any subsequent rechecks. Summing individual agent durations gives 6h 53m 29s because agents overlap.
- All 51 agents submitted a patch. The engine log matched all 3,327 recorded responses. The run used 1,990,743 output tokens and 3,390 shell actions. 174 actions returned a nonzero status, including routine checks and failing development tests.

## Grading checks

The first pass gave 31/51 solves in the original sandboxes and 31/51 in fresh ones. **Tasks 22, 24, 51 passed after restoring missing dependencies.** Those 3 extra solves came from replaying unchanged patches, bringing the confirmed total to 34/51. The model had one attempt per task.

For each task I tested the empty baseline and the reference solution separately. In some cases, the empty baseline could not compile, import the new interface or complete assertions. The raw grader calls those runs `no_tests`. I retained that label and reviewed the actual error alongside the passing reference. The CSV separates these from ordinary negative controls. A value of −1 under `live` means the grader did not yield an ordinary parsed test result.

When dependencies blocked a control I staged only dependency cache files inside fresh grading containers, checked both controls again and replayed the same saved patch. The agent never received the extra cache or a second attempt. The grader still ran offline. Go dependencies used pinned public modules and verified checksums. Task 51 used the pinned image's Node.js build headers. The diagnostic row is excluded from confirmed solves.

| Task | Original reference grade | Empty control after staging | Required tests passed by saved patch | Outcome |
| --- | --- | --- | ---: | --- |
| 14 | go_dependencies_missing | compile_rejection | 2/2 | solved |
| 15 | go_dependencies_missing | compile_rejection | 5/5 | solved |
| 17 | go_dependencies_missing | staged_import_not_declared | 0/2 | failed |
| 18 | go_dependencies_missing | staged_import_not_declared | 1/6 | failed |
| 22 | go_dependencies_missing | tests | 80/80 | solved |
| 24 | go_dependencies_missing | tests | 6/6 | solved |
| 28 | go_dependencies_missing | unresolved | 0/1 | unresolved |
| 40 | go_dependencies_missing | compile_rejection | 1/1 | solved |
| 51 | no_tests | tests | 10/10 | solved |

Empty baselines with reviewed import, compiler or test failures include tasks 02, 04, 16, 19, 20, 21, 25, 26, 27, 29, 30, 32, 34, 37, 39, 42, 43, 46, 47. Original positive controls that needed staging are listed above.

## What failed

These are symptoms from fresh replay. Tasks 03, 23, 33, 34, 37, 46, 48 passed at least one required check and missed exactly one. The score is binary for each task. A near miss earns no credit.

- **01** Two image cleanup checks failed, one for group covers and one for user profiles.
- **02** Mount parsing, source selection and error handling failed across several formats.
- **03** The multipart output differed at a line break.
- **07** The generated interface configuration commands did not match the required sequence.
- **08** Cache directory creation and recovery from invalid cache data failed.
- **17** Build failed. The patch expects two return values from CompileBytes and references missing CUE and YAML APIs.
- **18** Only one required test ran. Other packages failed to compile because an authentication constant was undefined.
- **19** The default authentication settings conflicted with the CUE schema.
- **23** The installed package parser missed a kernel case on Ubuntu.
- **28** The empty control needs an online Go version list. The diagnostic replay failed to compile because it used uint16 in place of netlink.HeaderType. No credit awarded.
- **33** The returned author identifier differed from the expected one.
- **34** A database configuration attribute was missing.
- **37** The work URL repeated the path prefix.
- **38** Several MARCXML author names lost punctuation.
- **39** Invalid artwork identifiers produced an unexpected error.
- **46** A mailbox operation made three requests where two were expected. Both live and fresh runs showed this.
- **48** The GUI cleanup assertion exceeded its one-second wait in both live and fresh runs. Timing sensitivity is possible.

## Provenance

The [pre-run plan](PROTOCOL.md) documents the method. I retained original attempts, patches, grades and control receipts locally. The public summary omits source changes, solutions, hidden test contents and private logs. The runner and grader hashes below identify the original local scripts. The [portable reproduction tools](../../../benchmark/README.md) adapt them to a new machine and have different hashes. Full reproduction requires the separate model, engine and benchmark inputs.

| Artifact | SHA-256 |
| --- | --- |
| HARD-51 ID list | `6e35e84708a26443e1746ae928940555a3188654c90f3a2eb691f4f699482bd1` |
| Model shard | `f93e47608f67cbf999a71f19692de8fce1e757e5d4d8b5934851b1902abda375` |
| Serving image | `55f7c617a80bce2bb31893bdde0c4629fa92fa9b845ff9eea6f67d213aa68961` |
| Protocol | `c71add343f5904133c7fb071f01370d6e8c09703518fdae749cba901d816c097` |
| Agent template | `a325cd3d7edd34d5ba35441cec28881dbc04e5910bcb4c62b520de542030e7d2` |
| Local runner | `a81520ccfffe7882ac065486f9f616c4e723530de88c4cd19f86a47dfe2179ca` |
| Grader | `4b72bc24bf804a8704001c0a2d5cf802e87f9f00bbf4f3416ffb7df5d587c3fa` |
