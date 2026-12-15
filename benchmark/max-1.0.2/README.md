# Reproduce the RTX 5090 Max setup

[Interactive study](https://jamesarslan.com/inkling-rtx-5090) · [40/51 result and evidence](../../results/hard51-max/README.md) · [Frozen protocol](../../results/hard51-max/PROTOCOL.md) · [Machine-readable profile](profile.json) · [Earlier medium setup](../README.md)

I ran all 51 SWE-bench Pro V2 HARD tasks with **Blackfrost Inkling-2-Mini-Derisked, DFlash2 and DUNNO 1.0.2 Minimal** on one RTX 5090. There was no additional LoRA. The agent was mini-SWE-agent 2.4.6. Pi and OMP were outside this test.

The first fresh replay passed 37 tasks. After restoring offline dependencies, the same patches passed on three more. The [comparison table](../../results/hard51-max/tasks.csv) includes both grades. The preceding run used a different checkpoint, engine, prompt, command limit and reasoning setting. The six-task gain cannot be attributed to Max alone.

## Check the records without a GPU

Run in Bash from the repository root with Python 3.11 or newer. These checks use the standard library only. They validate configuration and evidence consistency. A new inference run can produce different patches.

```bash
python3 -I -B benchmark/max-1.0.2/server.py self-test
python3 -I -B results/hard51-max/evidence/verify.py --medium-csv results/hard51/evidence/tasks.csv
```

## 1. Set up a separate run

Use an isolated x86-64 Linux or WSL2 machine with Bash, Git, Python 3.13 with venv, a local Docker Engine, Compose v2 and NVIDIA GPU support. The build targets SM120 with CUDA 13.3.1. The RTX 5090 has 32 GB of VRAM. Allow 28 GiB of host memory for the KV cache in addition to the OS, model loading, two 4 GiB agent sandboxes and a grader. Plan for **at least 300 GB of free disk** across the workspace, Docker storage and build cache. Task images alone occupied roughly 150 GB here. Start with one task if capacity is uncertain.

Keep unrelated credentials and workloads off the benchmark host. Docker access grants control of the host. Use a private Linux filesystem for the workspace. The runner checks for **more than 55 GiB free on the workspace volume**, even when Docker stores the images elsewhere.

**Free GPU 0 and loopback port 8897 first.** Both portable setups advertise `Inkling-2-Mini-Derisked`. The [daily server](../../recipe/README.md#later-sessions) uses the merged Harness Hub shard (`f93e47608f67…`). This run requires the Blackfrost shard (`b1156b5d53dd…`). Close interactive clients and run `python recipe/deploy.py stop` from the repository root in the daily server's environment if it is running. Stop any other model server on that GPU through its own launcher.

From the repository root, use a fresh Bash shell for the remaining steps. Keep the Max workspace and Python environment separate from the daily installation.

```bash
set -euo pipefail
umask 077
cd benchmark
export HARD51_PROFILE=max-1.0.2
export HARD51_HOME="$HOME/hard51-max-102"
export HARD51_KEY_FILE="$HARD51_HOME/api-key"
mkdir -m 700 "$HARD51_HOME"
python3.13 -m venv "$HARD51_HOME/venv"
source "$HARD51_HOME/venv/bin/activate"
python -m pip install 'mini-swe-agent==2.4.6' 'litellm==1.113.3' 'tokenizers==0.23.3' 'huggingface_hub==2.7.0'
python -m pip freeze > "$HARD51_HOME/packages.txt"
python -I -B max-1.0.2/server.py source
python -I -B max-1.0.2/server.py config
```

The [server helper](server.py) fetches [DUNNO v1.0.2](https://github.com/lotar/dunno-engine/tree/7865a7d5a0988df875aa66b057668babf30d4101) into `$HARD51_HOME/dunno`. It checks the revision and file hashes, then copies the original [mini_local.yaml](https://github.com/lotar/dunno-engine/blob/7865a7d5a0988df875aa66b057668babf30d4101/swebench/mini_local.yaml) and [host_mini_swe_try_finally.patch](https://github.com/lotar/dunno-engine/blob/7865a7d5a0988df875aa66b057668babf30d4101/swebench/host_mini_swe_try_finally.patch) into `$HARD51_HOME`. The Max runner imports the pinned helper functions for Bash pipelines, stall warnings and patch capture. No GNU patch step is needed for this runner. The [upstream fixture fix](https://github.com/lotar/dunno-engine/pull/7) addresses a separate test setup problem.

## 2. Pin Scale and smoke-test isolation

The following online step fetches only the [pinned Scale V2](https://github.com/scaleapi/SWE-bench_Pro-os/tree/66f92766bba642462d4bbe5479e83f91f9211862/v2) files needed by the host and the first task image. The [image lock](../images.json) fixes both order and image digests. The agent has no host mounts, network, Docker socket, API key, test package or solution files. A separate grader receives the verifier after patch capture.

```bash
repo="$HARD51_HOME/scale"
git init -q "$repo"
git -C "$repo" remote add origin https://github.com/scaleapi/SWE-bench_Pro-os.git
git -C "$repo" fetch --filter=blob:none --depth=1 origin 66f92766bba642462d4bbe5479e83f91f9211862
{
  printf '%s\n' '/LICENSE*' '/v2/SHA256SUMS' '/v2/hard51_ids.txt'
  python -I -B -c 'import json; print(*("/v2/tasks/"+k+"/" for k in json.load(open("images.json"))), sep="\n")'
} | git -C "$repo" sparse-checkout set --no-cone --stdin
git -C "$repo" -c core.autocrlf=false checkout --detach FETCH_HEAD
python -I -B prepare.py check
python -I -B test_hygiene.py
python -I -B prepare.py pull 1 1
python -I -B run.py smoke
python -I -B prepare.py controls 1 1
```

The smoke test uses a scripted submission without a model. Inspect `$HARD51_HOME/receipts/controls/01.json` before proceeding. The reference must pass, and the empty control must fail for an understood reason. Retain all original control records.

## 3. Fetch weights and build the engine

Review the [Blackfrost checkpoint](https://huggingface.co/Blackfrost-AI/Inkling-2-Mini-Derisked/tree/c352150aacc7d0ca4f6e4f4994cfe39b1077daa8), [Inco AI drafter](https://huggingface.co/incoai/Inkling-2-Mini-DFlash2/tree/4f9088ea66c21f2b99ed657d1941c306b03e84d2) and upstream terms. Downloads and the CUDA build require internet access. This helper downloads the two pinned models without an account token. It reads no remote model code. It verifies the hashes listed in [profile.json](profile.json) and skips files that are already present.

```bash
python -I -B max-1.0.2/server.py weights
python -I -B max-1.0.2/server.py build
```

**Choose the run size before pulling more images.** For a one-task trial, skip the next block. For all 51 tasks, prepare the remaining images and controls now.

```bash
python -I -B prepare.py pull 2 51
python -I -B prepare.py controls 2 51
```

The build pins [MiaAI 43aa991](https://github.com/MiaAI-Lab/Inkling-2-Mini-RTX-PRO-6000-TensorFold/tree/43aa991e943862881d1c68549bb3be52c5966210) and uses the release's [TensorFold commit](https://github.com/jschmied/TensorFold/tree/dc2ca8a1785df6ee5c8489ee7cd18e29cf7b4568). The public helper fetches the MiaAI checkout during the build. The recorded run supplied the same patches from a local checkout. After upstream checksum validation, the helper adjusts only the staged copy of CUDA patch 0068 using the [same normalization](../../recipe/deploy.py). MiaAI already sets the row cap to 8192. The correction retains a 4096 default. See [the upstream fix](https://github.com/lotar/dunno-engine/pull/9). Native CPU build, SM120, six build jobs, 81 patches, expected patch label `2a7af968d797`. A rebuilt image can have a different image ID due to CPU and package differences.

## 4. Start the server and run the selected tasks

Review the remaining controls and keep any unresolved cases in the denominator. The following commands start a separate local Compose project using [the upstream 5090 stack](https://github.com/lotar/dunno-engine/blob/7865a7d5a0988df875aa66b057668babf30d4101/rtx5090/docker-compose.yml). Start creates an owner-only key, verifies model files, waits for health and checks the read-only mounts, authentication and alias. The portable setup binds the proxy to `127.0.0.1:8897`. The recorded Windows run used `127.0.0.1:18977` for isolation. The engine is internal. Keep raw Docker configuration, keys and private logs out of public reports.

```bash
python -I -B max-1.0.2/server.py start
```

The startup check makes no inference request. For **one task**, run `python -I -B run.py 1 1`. This counts as the first attempt for task 01. Inspect `$HARD51_HOME/receipts/tasks/01.json` and [stop the server](#stop-the-max-server) when finished. To continue from that trial in the same workspace, pull the remaining images and run the controls for IDs 2–51 as shown in step 3. With the Max server running, use `python -I -B run.py 2 51`.

For **all 51 tasks from scratch**, use the following commands.

```bash
python -I -B run.py 1 51
python -I -B prepare.py report
```

When continuing a run, restore the exported variables and activate the existing venv. Keep the same workspace. Use `python -I -B max-1.0.2/server.py check` to verify an existing deployment, or `start` after a clean stop. Keep interrupted directories and investigate before continuing. Never resample a poor result. Run `python -I -B prepare.py report` to count the completed tasks. It lists missing tasks under review.

## Stop the Max server

The server can keep running after an interrupted command. If your original shell is still open in `benchmark/`, skip the next block. Otherwise, open Bash at the repository root and restore the original workspace. Substitute your actual path if it differs.

```bash
# New shell only, from the repository root
cd benchmark
export HARD51_PROFILE=max-1.0.2
export HARD51_HOME="$HOME/hard51-max-102"
export HARD51_KEY_FILE="$HARD51_HOME/api-key"
source "$HARD51_HOME/venv/bin/activate"
```

Record the local image ID and verify effort and seed counts before stopping. Keep the server dedicated to the run. The two counts should equal the recorded completion count for that session, including any interrupted requests that produced responses. Review discrepancies individually. The following prints only the matching settings and their counts. If there are no matches, inspect the logs privately and stop the server with the final command.

```bash
docker logs inkling-hard51-max-engine 2>&1 | grep -Eo '(effort|seed)=[[:alnum:]_.]+' | sort | uniq -c \
  || printf '%s\n' 'No counts available. Review the engine logs privately before stopping.'
```

Once grading and your checks are complete, stop this Compose project before [returning to everyday coding](../../recipe/README.md#later-sessions). The workspace retains the weights and receipts.

```bash
python -I -B max-1.0.2/server.py stop
```

## Exact settings for the published run

| Layer | Value |
| --- | --- |
| Weights | Derisked shard SHA-256 `b1156b5d53ddabf927a8e3f209eebc5da610d2b90ed8c14a6a945b78080bef21` |
| Drafter | DFlash2 SHA-256 `217980ab00d116693fa5946df7bbfd967caf5fac1f529afd541fbd470ddb54ee` |
| Engine | DUNNO 1.0.2, RTX 5090 B_ring, FP8 full KV, BF16 ring KV, 28 GiB host KV instead of 38, four slots, vision enabled |
| Precision | FP8 attention weights, tensor-core FP8 attention, tensor-core prefill and four-over-six disabled. Answer temperature override unset |
| Proxy | Minimal, structured compaction at 210,000 of 262,144 tokens, minimum yield 24,000 characters, delete-only disabled, no arbiter |
| Request | Chat completions, Bash tool, parallel tool calls, max effort, temperature 1, seed 113, 65,536 maximum output tokens, top-p 1 and top-k 0 as server defaults |
| Execution | One unique attempt ID per agent, two concurrent workers, one grader, 600-second HTTP timeout, no model retries, no step or cost cap |
| Time limits | 300 seconds per shell command, 2,940 seconds soft and 3,000 seconds hard per task |
| Isolation | One CPU, 4 GiB, 1,024 PIDs per task, no network, no host mounts, original task instruction and Linux AMD64 image digest |

## How to interpret a new run

The public runner is a portable adaptation using mini-SWE-agent's DockerEnvironment and direct local HTTP. It differs from DUNNO’s Harbor integration. Native builds, model scheduling and task execution can vary even at the same seed. The public helper does not recreate the Windows GPU reservation, restart or launch receipts.

`prepare.py report` is a conservative first pass. It withholds credit for inconclusive controls. It does not automatically reproduce the manual reviews or dependency rechecks in the [published audit](../../results/hard51-max/README.md). Preserve each captured patch hash, live result and fresh replay. If offline dependencies block grading, stage verified resources only in fresh grading containers and rerun the empty control, reference and unchanged submission. Keep the original receipts and document every exception.

The [special cases](../../results/hard51-max/checks.csv) describe the nine dependency checks and the empty-control reviews. The three extra passes were tasks 22 and 24 with verified Go modules, and 51 with the image's own Node headers available to node-gyp. Task 28 remained unresolved and earned zero credit. A verifier for the [evidence records](../../results/hard51-max/evidence/verify.py) can check internal consistency without weights. It cannot independently execute model-generated patches or certify inference.

### How the three rechecks worked

The [frozen dependency manifests](../recheck-manifests.json) contain only paths, version information and checksums. The repository verifier checks all nine manifests against both studies. For each task, the cache hash is SHA-256 over the UTF-8 bytes of the task's JSON object serialized with sorted keys, compact separators and no trailing newline. Only the graders received these dependencies.

1. Use a separate, pristine copy of the exact task image for each of the empty control, reference and submitted patch. Apply each patch before staging. Keep networking disabled during verification. Keep the original grades and record the saved patch hash before and after the recheck.
2. For the two Vuls tasks, stage the listed Go module download files after checking them against the module sums and the recorded hashes. Task 22 used 44 files and task 24 used 36. Query `go env GOMODCACHE` inside the grader and place the listed relative paths under its `cache/download` directory immediately before the unmodified verifier runs. Both empty controls failed. The reference and submission passed 80/80 and 6/6 respectively by task.
3. For Tutanota task 51, verify the pinned image has Node 18.20.8 and node-gyp 9.0.0. Within the fresh grader copy `/usr/local/include/node` to `/root/.cache/node-gyp/18.20.8/include/node` and write the digit 9 followed by a newline to the version directory's `installVersion` file. Validate the tree and marker against manifest 51. The tree hash covers the SHA-256 listing of 2,324 header and gypi files in byte-sorted relative path order starting at `./`. The empty control passed 2/10. The reference and submission each passed 10/10.

The remaining six dependency reviews added no points. No dependency archive, solution or hidden test is distributed here. If your cache, patch or control outcomes differ, record those differences before making a comparison.

### What was tested after packaging

I checked the source and model pins, build preparation, resolved Compose configuration, both runner profiles, the Max helper tests and a scripted submission on the first pinned task. The measured run used the Windows launcher and the original local WSL runner. I did not repeat the CUDA build and the full 51-task inference run with this portable adaptation.
