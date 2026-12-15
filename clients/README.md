# Connect Pi or Oh My Pi to the daily Inkling server

I use [Oh My Pi 19.4.9](https://github.com/can1357/oh-my-pi/releases/tag/v19.4.9) for everyday work and [Pi 1.8.0](https://docs.pi.dev/latest/quickstart) for Pi20. Both profiles share one [daily Inkling server](../recipe/README.md).

| What the profile shows | What it selects |
| --- | --- |
| Provider `dunno-inkling` | OpenAI-compatible API at `http://127.0.0.1:8897/v1` |
| Model ID `Inkling-2-Mini-Derisked` | A compatibility alias. The daily server loads original Inkling-2-Mini with Harness Hub merged once. |
| Pi suffix `:medium` or OMP flag `--thinking medium` | Explicit medium reasoning, with 32,768 output tokens configured per request and a 262,144-token context |

For [HARD-51 Max](../benchmark/max-1.0.2/README.md), use its dedicated mini-SWE-agent runner and keep these clients closed during the run. The Max server reuses the same alias and port with different weights, key and engine. For Qwen4 Pi-Agent v5.0, use its [separate llama.cpp recipe](../recipe/qwen4/README.md).

## 1. Prepare separate profiles

Use Python 3.11+ and the client of your choice. For Pi, install the tested release with `npm install -g --ignore-scripts @earendil-works/pi-coding-agent@1.8.0`. For OMP use the binary from the release link above.

In the **server’s Linux shell**, start the daily server once. Its startup includes the smoke test. If it is already running, [verify the files and run the smoke test](../recipe/README.md#later-sessions). Check that the merged shard SHA-256 begins with `f93e47608f67` and the test reports `medium chat OK`.

In the **client’s shell**, run one command from this repository's root. The command creates both profiles, so skip this step if you already created them. On Linux or in the same WSL distribution as the server, use the standard key location.

```bash
python -I -B clients/init.py
```

On Windows with the server in WSL, substitute your actual distribution name from `wsl.exe --list --quiet`. The WSL default user must be the one who launched the server.

```powershell
python -I -B clients/init.py --wsl-key Ubuntu
```

For an existing local DUNNO installation, `--key-file` accepts a private single-line key file or an existing Compose environment file containing one `DUNNO_API_KEY`. Pass the file path only. The client calls [key.py](key.py) for each credential lookup. The generated profiles store the helper command and the key location. They contain no token. Avoid logging its output. Regenerate profiles if you move this checkout or the Python installation.

[init.py](init.py) creates `~/.config/inkling-local/pi` and `~/.config/inkling-local/omp`. If either exists it stops. Choose a fresh `--root` for a separate experiment and adjust the paths below. The OMP files are JSON syntax in YAML files. All 19 roles, including judge and vision, select the local provider. The [offline overlay](offline.yml) disables optional services and fallback. The profiles are independent of existing account databases.

## 2. Try a short prompt

Choose one client. Start at the repository root so the overlay path resolves. The expected answer is `INKLING_OK`. Use the variables for your shell in the next section.

### Windows PowerShell

```powershell
$profiles = Join-Path $HOME '.config/inkling-local'
$overlay = (Resolve-Path 'clients/offline.yml').Path
```

For Pi, run the following command.

```powershell
pi --agent-dir "$profiles/pi" --offline --model dunno-inkling/Inkling-2-Mini-Derisked:medium --no-mcp --no-extensions --no-skills --no-context-files --no-session -p "Reply INKLING_OK without tools."
```

For OMP, set the two path variables above in a dedicated PowerShell window first. The environment variable below applies to that window and its child processes.

```powershell
$env:PI_CODING_AGENT_DIR = "$profiles/omp"
omp --offline --config "$overlay" --preset inkling --thinking medium --no-tools --no-context-files --no-session -p "Reply INKLING_OK without tools."
```

### Linux or WSL

```bash
profiles="$HOME/.config/inkling-local"
overlay="$PWD/clients/offline.yml"
```

For Pi, run the following command.

```bash
pi --agent-dir "$profiles/pi" --offline --model dunno-inkling/Inkling-2-Mini-Derisked:medium --no-mcp --no-extensions --no-skills --no-context-files --no-session -p 'Reply INKLING_OK without tools.'
```

For OMP, use the same path variables and run this command.

```bash
PI_CODING_AGENT_DIR="$profiles/omp" omp --offline --config "$overlay" --preset inkling --thinking medium --no-tools --no-context-files --no-session -p 'Reply INKLING_OK without tools.'
```

If the client cannot connect, check the [daily server](../recipe/README.md#later-sessions) first. If that passes but the client gets HTTP 401, check its profile directory and key source. For a Windows client, confirm the WSL distribution and default user. Keep the key out of prompts and logs.

## 3. Use your coding tools

Once the short prompt works, switch to a trusted project in the same terminal. Use one of the commands below to enable tools. For PowerShell, keep the variables above.

```powershell
pi --agent-dir "$profiles/pi" --offline --model dunno-inkling/Inkling-2-Mini-Derisked:medium
```

```powershell
$env:PI_CODING_AGENT_DIR = "$profiles/omp"
omp --offline --config "$overlay" --preset inkling --thinking medium
```

For Linux or WSL, choose one of the following.

```bash
pi --agent-dir "$profiles/pi" --offline --model dunno-inkling/Inkling-2-Mini-Derisked:medium
```

```bash
PI_CODING_AGENT_DIR="$profiles/omp" omp --offline --config "$overlay" --preset inkling --thinking medium
```

My daily prompt asks the agent to make a focused change, run the relevant checks with time limits and report anything unverified. For a known file I ask it to read first and edit only the relevant lines. I only enable MCP servers needed for the task.

- Keep trusted skills under the appropriate profile's `skills/<name>/SKILL.md`. Pi can also load skill paths from `settings.json`. Check each client's loaded skills before giving it a project.
- I tested browser screenshots, image input and a Blender connection separately. Configure your own trusted servers in each profile's `mcp.json`. Start with one local stdio server. An isolated browser profile avoids sharing a signed-in browser. OMP and Pi interpret server timeout values differently. I used 45,000 milliseconds in OMP and 45 seconds in Pi.
- Web search, hosted documentation, shell commands and MCP servers can still send traffic. Offline mode controls provider behavior. Use network isolation and a disposable account for untrusted code. Keep personal MCP configs and credentials out of Git.

## 4. Repeat the three-seed Pi20 comparison

The [Inkling study](https://jamesarslan.com/inkling-rtx-5090) covers this 20-task comparison and the separate HARD-51 benchmark. Close interactive sessions before timing Pi20 and keep the daily Inkling server running alone on the GPU.

Use the [public Pi20 suite](https://github.com/jamesarslan/pi20-bench/tree/b8314412775d5c748f1f709f6d5d77b47a5f9e1b) on a disposable machine with the toolchains in its README. Agent commands and generated code execute with the permissions of that account. The public runner disables unrelated tools, personal skills, extensions and MCP, and runs its own seed hook. No daily prompt was used in the benchmark.

From a separate parent directory on the same host as your client, run in Bash. Use a fresh output directory for each checkpoint. The example runs the selected Harness Hub configuration.

```bash
git clone https://github.com/jamesarslan/pi20-bench.git
cd pi20-bench
git checkout --detach b8314412775d5c748f1f709f6d5d77b47a5f9e1b
python pi20.py list
python tests/smoke_pi.py
for seed in 113 227 349; do
  python pi20.py run --profile "$HOME/.config/inkling-local/pi" \
    --provider dunno-inkling --model Inkling-2-Mini-Derisked \
    --thinking medium --seed "$seed" --tasks all20 --output "runs/hh-$seed" || break
done
```

I used Windows for the reported runs. The public launcher keeps the original fixtures and adds isolation checks. It postdates the original sweep. Check the backend's seed and effort fields, record the actual mounted shard, and count timeouts. Fixed seeds do not guarantee identical traces.

[Results and per-seed totals](../results/pi20/README.md) · [Study design](../results/pi20/PI_PROTOCOL.md) · [Pi20 task descriptions](https://github.com/jamesarslan/pi20-bench/blob/b8314412775d5c748f1f709f6d5d77b47a5f9e1b/reports/2026-12-12/TASKS.md)
