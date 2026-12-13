# SWE-bench Pro V2 HARD-51 on one RTX 5090

| Experiment | Instructions | First replay | After offline checks |
| --- | --- | ---: | ---: |
| Derisked · DUNNO 1.0.2 · Max | **[Start with the Max guide](max-1.0.2/README.md)** | 37/51 | [40/51](../results/hard51-max/README.md) |
| Harness Hub · DUNNO 1.0.0 · Medium | Use the steps below | 31/51 | [34/51](../results/hard51/README.md) |

Each profile uses a different template and a separate private workspace. The runner defaults to medium. For the Max experiment, follow the linked guide from the beginning. [Recheck manifests](recheck-manifests.json) cover the nine tasks reviewed with frozen offline dependencies in both studies.

## Earlier medium run

The [published task table](../results/hard51/evidence/tasks.csv) records **34 solved, 16 failed, one unresolved** across the 51 official IDs. The [pre-run protocol](../results/hard51/evidence/PROTOCOL.md) keeps the unresolved task in the denominator. The confirmed fraction is 34/51 (66.7%). Even if the missing grade were positive, the result would be 35/51 (68.6%). This was an independent local run, outside the official leaderboard.

There are three ways to use this directory. Check the published counts without a model, smoke-test the agent and a single offline container, or generate a new set of patches and replay them. These scripts adapt our original runner for a private Linux workspace. They do not include upstream tasks, tests, reference patches, images, model weights, credentials or private logs.

## 1. Check the evidence in seconds

From this repository’s root, use Python 3.11 or newer. These commands use the standard library only. They do not contact Docker, the internet or a model.

```bash
cd benchmark
python -I -B prepare.py self-test
python -I -B prepare.py self-test --evidence ../results/hard51/evidence/tasks.csv
```

[images.json](images.json) contains the ordered public task IDs and Linux AMD64 image digests from the original controls. The self-test checks the lock checksum, reconstructs the upstream manifest hash, exercises synthetic grader decisions and optionally matches every CSV index, ID and digest before checking test counts, control rewards and replay outcomes. This checks consistency. Independent verification of a solve requires running the corresponding patch and tests.

## 2. Prepare inputs on Linux or WSL2

Continue from `benchmark/` in **Bash** on Linux AMD64. Use a disposable machine or dedicated VM with Git, curl, a Python 3.13 interpreter with venv and a trusted local Docker Engine. The commands below use the Docker CLI at `/usr/bin/docker` and the local Unix socket at `/var/run/docker.sock`. A native Linux filesystem is important for executable bits, case sensitivity and owner-only permissions. On WSL, use your Linux home directory for the work area.

The host orchestrator can control Docker. Treat benchmark code and model patches as untrusted. Keep unrelated credentials and sensitive files off the machine. The runner gives each task one CPU, 4 GiB RAM, 1,024 PIDs, no network, no host mounts, no Docker socket and no elevated privileges. Allow room for up to two concurrent agents and a separate grader. The images can occupy a lot of disk. Start with one task and check both the Docker storage volume and workspace. The runner requires over 55 GiB free on the workspace volume.

**Online setup.** Review the upstream terms for [Scale V2](https://github.com/scaleapi/SWE-bench_Pro-os/tree/66f92766bba642462d4bbe5479e83f91f9211862/v2), [the DUNNO template](https://github.com/lotar/dunno-engine/blob/v1.0.1/swebench/mini_local.yaml) and [mini-SWE-agent](https://github.com/SWE-agent/mini-swe-agent). The following creates a new, private work area. Keep the environment variables for subsequent steps. To resume, set them back to the same paths and activate the existing virtual environment.

```bash
set -euo pipefail
umask 077
export HARD51_PROFILE=medium
export HARD51_HOME="$HOME/hard51-local"
export HARD51_KEY_FILE="$HOME/.config/inkling-local/api-key"
mkdir -m 700 "$HARD51_HOME"
python3.13 -m venv "$HARD51_HOME/venv"
source "$HARD51_HOME/venv/bin/activate"
python -m pip install 'mini-swe-agent==2.4.6'
python -m pip freeze > "$HARD51_HOME/packages.txt"

repo="$HARD51_HOME/scale"
git init -q "$repo"
git -C "$repo" remote add origin https://github.com/scaleapi/SWE-bench_Pro-os.git
git -C "$repo" fetch --filter=blob:none --depth=1 origin 66f92766bba642462d4bbe5479e83f91f9211862
{
  printf '%s\n' '/LICENSE*' '/v2/SHA256SUMS' '/v2/hard51_ids.txt'
  python -I -B -c 'import json; print(*("/v2/tasks/"+k+"/" for k in json.load(open("images.json"))), sep="\n")'
} | git -C "$repo" sparse-checkout set --no-cone --stdin
git -C "$repo" -c core.autocrlf=false checkout --detach FETCH_HEAD
curl -fSsL https://raw.githubusercontent.com/lotar/dunno-engine/v1.0.1/swebench/mini_local.yaml \
  -o "$HARD51_HOME/mini_local.yaml"
python -I -B prepare.py check
python -I -B prepare.py pull 1 1
```

The check pins Scale’s commit, checksum list, 51 IDs, 510 task files, Docker references and the prompt’s SHA-256. The prompt came from DUNNO **v1.0.1**, while the serving engine was **1.0.0**. Pull uses immutable digests and explicitly requests Linux AMD64. If a digest or template becomes unavailable, preserve the error and avoid silently substituting a newer tag. Record your dependency versions. The runner pins the agent version but does not freeze all transitive packages.

## 3. Test the sandbox and controls

After pulling the selected images, these commands operate locally. The smoke test uses a scripted single Bash submission in task 01. It makes no model request, reads no bearer and saves no attempt. The controls then run the upstream verifier independently against the untouched baseline and reference solution.

```bash
python -I -B run.py smoke
python -I -B prepare.py controls 1 1
```

Review `$HARD51_HOME/receipts/controls/01.json`. An ordinary valid control has a rejected empty patch and a passing reference, both with parsed test results. A failed dependency setup or an empty test list needs review. The control command refuses to overwrite an existing receipt. Use inclusive ranges of still-unprocessed IDs for additional pulls and controls.

## 4. Generate and grade

Follow the [server recipe](../recipe/) first. The runner connects to the local Minimal endpoint at `http://127.0.0.1:8897`, with redirects and HTTP proxies disabled. It reads a single raw token from the owner-only file specified by `HARD51_KEY_FILE`. Keep that file outside the repository. Verify that the client can reach the same loopback address in WSL. Do not expose the API publicly.

Before starting, verify the serving image, mounted read-only model and GPU settings. The original Windows launcher checked the deployment, reserved the GPU and audited local engine logs for seed and effort before releasing it. This portable runner checks Minimal health and the requested settings. **It cannot verify what weights an API actually serves.** Use a dedicated server and independently record the mount, hash and server logs.

| Published setting | Value |
| --- | --- |
| Checkpoint | Original Inkling-2-Mini with Harness Hub Pi adapter, selected on a separate development suite |
| Model shard SHA-256 | `f93e47608f67cbf999a71f19692de8fce1e757e5d4d8b5934851b1902abda375` |
| Engine image ID | `sha256:55f7c617a80bce2bb31893bdde0c4629fa92fa9b845ff9eea6f67d213aa68961` |
| Server | DUNNO 1.0.0 Minimal with DFlash2, one RTX 5090 |
| API alias | `Inkling-2-Mini-Derisked` across deployments, including this adapted checkpoint |
| Requests | Local chat completions, medium effort, temperature 1, seed 113, 32,768 maximum output tokens per call, parallel tool calls enabled |
| Agent | mini-SWE-agent 2.4.6 DefaultAgent, upstream prompt and observation format, original instruction, standard Bash tool |
| Limits | One attempt per ID, 60 seconds per shell command, no step cap, soft stop at 2,940 seconds and hard stop at 3,000 seconds |

For a complete reproduction, prepare the remaining inputs first, inspect any control failures, then run all 51 in manifest order with at most two agent workers and one grader. Review endpoint and resource use before starting. This can take hours.

```bash
python -I -B prepare.py pull 2 51
python -I -B prepare.py controls 2 51
python -I -B run.py 1 51
python -I -B prepare.py report
```

For a one-task trial, run `python -I -B run.py 1 1` after step 3 instead. That consumes the attempt for ID 01. Completed receipts are skipped on resumption. Never resample a task after a model response. Stop on infrastructure errors, keep interrupted directories and investigate before continuing. A verifier failure can justify regrading the **same captured patch**. Keep the original grades.

## 5. Interpret the result

- `attempts/NN/` under the private workspace holds the captured diff, usage records, metadata and separate live and replay grades. The runner executes `git add -A` and `git diff --cached` before installing tests. Shell actions with nonzero exit status count as tool errors, including failing development tests.
- `receipts/tasks/NN.json` joins the agent and grader records. The primary grade applies the saved patch to a fresh container with the same digest, using Scale’s replay command and unmodified verifier. The live grade is diagnostic. Only full satisfaction of the required tests earns a solve. A missing test, an application error or a setup failure needs inspection.
- `prepare.py report` is a conservative **first-pass** summary of the original offline grades. Missing rows and inconclusive controls remain in review, with denominator 51. It does not automate the published run’s manual decisions or dependency recovery. Never publish private execution logs, raw patches, solutions, test contents or bearer files.

### Why the published table includes rechecks

The original fresh grader awarded **31 positive rewards** before control review. A stricter automatic count that also requires ordinary parsed tests on both controls leaves 15 solved, 8 failed and 28 rows for review. In 19 of those rows the empty control had a reviewed rejection. Nine needed dependency investigation. Staging restored three additional solves on IDs **22, 24 and 51**, bringing the audited result to 34/51.

The first offline pass could not always fetch dependencies that an upstream verifier might expect. For the published results, cache recovery happened **only inside fresh grading containers**, never in an agent’s work area. Both controls and the identical saved patch were rerun with the same authenticated cache, keeping the original receipts. A new attempt was never requested.

| IDs | Review performed in the published run |
| --- | --- |
| 14, 15, 17, 18, 22, 24, 40 | Staged verified public Go modules. Some negative controls failed to compile or lacked declarations for an author-test import. The CSV distinguishes these from ordinary parsed test failures. |
| 51 | Copied the pinned image’s own Node 18.20.8 header tree into the native node-gyp 9 cache, checked the copy and used its installation marker. |
| 28 | The offline empty control still needed a Go version list. Its diagnostic replay remained unscored. |
| Other rows with `empty_review=reviewed_rejection` | Inspected the original empty-control errors alongside the passing reference. Retained the original raw labels. |

Use the [per-task evidence](../results/hard51/evidence/tasks.csv) to distinguish original grades from recovered grades. For a new run, document any dependency source and checksum, recheck both controls, preserve the captured patch hash and report uncertain outcomes separately. Do not assume the same exceptions apply to a new run. One local run with these settings does not establish a model or engine ranking.
