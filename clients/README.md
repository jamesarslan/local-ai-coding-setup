# Run Pi or OMP on your local model

I use [Oh My Pi 19.4.9](https://github.com/can1357/oh-my-pi/releases/tag/v19.4.9) for everyday work and [Pi 1.8.0](https://docs.pi.dev/latest/quickstart) for the small coding benchmark. Both clients use the [same server](../recipe/README.md). HARD-51 uses [mini-SWE-agent](../benchmark/README.md) instead.

## 1. Prepare separate profiles

Use Python 3.11+ and the client of your choice. For Pi, install the tested release with `npm install -g --ignore-scripts @earendil-works/pi-coding-agent@1.8.0`. For OMP use the binary from the release link above. Run the server smoke test before giving a client access to the key.

From the repository root, run **one** of these commands. On Linux or in the same WSL distribution as the server, use the standard key location.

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

Run these in a trusted working directory. Save the absolute path of this checkout before changing directories. For your first test, stay in the repository root.

### Windows PowerShell

```powershell
$profiles = Join-Path $HOME '.config/inkling-local'
$overlay = (Resolve-Path 'clients/offline.yml').Path
pi --agent-dir "$profiles/pi" --offline --model dunno-inkling/Inkling-2-Mini-Derisked:medium --no-mcp --no-extensions --no-skills --no-context-files --no-session -p "Reply INKLING_OK without tools."
```

For OMP, use a dedicated terminal. This variable selects its agent directory for the current process.

```powershell
$env:PI_CODING_AGENT_DIR = "$profiles/omp"
omp --offline --config "$overlay" --preset inkling --thinking medium --no-tools --no-context-files --no-session -p "Reply INKLING_OK without tools."
```

### Linux or WSL

```bash
profiles="$HOME/.config/inkling-local"
overlay="$PWD/clients/offline.yml"
pi --agent-dir "$profiles/pi" --offline --model dunno-inkling/Inkling-2-Mini-Derisked:medium --no-mcp --no-extensions --no-skills --no-context-files --no-session -p 'Reply INKLING_OK without tools.'
PI_CODING_AGENT_DIR="$profiles/omp" omp --offline --config "$overlay" --preset inkling --thinking medium --no-tools --no-context-files --no-session -p 'Reply INKLING_OK without tools.'
```

Expected answer from each client is `INKLING_OK`. The endpoint is `http://127.0.0.1:8897/v1`. The historical API alias contains `Derisked` even when the mounted weights are the original model plus Harness Hub. Check the [merged model hash and server smoke test](../recipe/README.md) before comparing runs.

## 3. Use your coding tools

For a normal session, keep the profile, model, effort and offline flags. Remove the prompt and the test-only flags beginning with `--no-`. In PowerShell, with the variables above, use either client in its own terminal.

```powershell
pi --agent-dir "$profiles/pi" --offline --model dunno-inkling/Inkling-2-Mini-Derisked:medium
```

```powershell
$env:PI_CODING_AGENT_DIR = "$profiles/omp"
omp --offline --config "$overlay" --preset inkling --thinking medium
```

My daily prompt asks the agent to make a focused change, run the relevant checks with time limits and report anything unverified. For a known file I ask it to read first and edit only the relevant lines. I only enable MCP servers needed for the task.

- Keep trusted skills under the appropriate profile's `skills/<name>/SKILL.md`. Pi can also load skill paths from `settings.json`. Check each client's loaded skills before giving it a project.
- I tested browser screenshots, image input and a Blender connection separately. Configure your own trusted servers in each profile's `mcp.json`. Start with one local stdio server. An isolated browser profile avoids sharing a signed-in browser. OMP and Pi interpret server timeout values differently. I used 45,000 milliseconds in OMP and 45 seconds in Pi.
- Web search, hosted documentation, shell commands and MCP servers can still send traffic. Offline mode controls provider behavior. Use network isolation and a disposable account for untrusted code. Keep personal MCP configs and credentials out of Git.

## 4. Repeat the three-seed Pi20 comparison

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
