# Run Inkling for everyday coding on one RTX 5090

For interactive work in **Pi or Oh My Pi (OMP)**, start here. I chose this setup after it finished [60 of 60 Pi20 attempts](../results/pi20/README.md) cleanly across three seeds. Those were 20 development tasks repeated three times. The [interactive study](https://jamesarslan.com/inkling-rtx-5090) explains how the results changed on a different set of 51 repository issues.

| Choose by goal | Everyday coding | [Reproduce the 40/51 Max run](../benchmark/max-1.0.2/README.md) |
| --- | --- | --- |
| Checkpoint | Original Inkling-2-Mini with Harness Hub Pi merged once | Blackfrost Inkling-2-Mini-Derisked without extra LoRA |
| Model shard SHA-256 prefix | `f93e47608f67` | `b1156b5d53dd` |
| Server | DUNNO 1.0.0 Minimal | DUNNO 1.0.2 Minimal |
| Client and output limit | Pi or OMP, medium, 32,768 tokens | mini-SWE-agent, max, 65,536 tokens |
| Disk budget | About 100 GB | At least 300 GB for the full benchmark |

Both servers load DFlash2 separately. Both advertise `Inkling-2-Mini-Derisked` at `http://127.0.0.1:8897/v1`. **The alias alone cannot identify the weights.** Check the shard hash and the running service with the matching helper below. Setting effort to `max` in Pi still uses the everyday weights and engine.

For the earlier 34/51 experiment on the daily weights, use the [medium benchmark runner](../benchmark/README.md). For Qwen4 Pi-Agent v5.0 with llama.cpp, follow the [Qwen4 recipe](qwen4/README.md).

## Before you start

Use an x86‑64 Linux shell or a WSL2 Linux distribution with a local Docker Engine, Compose v2, NVIDIA GPU access, Git, Bash and Python 3.12–3.14 with venv. On Windows, enable GPU support and Docker Desktop integration for the distribution. Run the server steps **inside that distribution** as the same user throughout. Use its Linux filesystem for the files and key.

Plan for a 32 GB RTX 5090, a driver compatible with the upstream CUDA 13.3.1 build, at least 64 GB host RAM and sufficient VM memory for **28 GiB of host KV cache** plus the system and build. The two model copies and drafter take roughly 42 GB. Allow extra space for Docker images, the download cache and the build.

**Run one model server at a time.** Both Inkling setups use GPU 0 and bind the same port. A llama.cpp server on a different port can still occupy the GPU. Check the GPU and container names before starting a new service.

```bash
nvidia-smi
docker ps -a --format 'table {{.Names}}\t{{.Status}}\t{{.Ports}}'
```

- If `dunno-5090-engine` and `dunno-5090-proxy` are already running from this recipe, [check the existing installation](#later-sessions).
- If `inkling-hard51-max-engine` is running, let the benchmark finish and [stop Max in its own workspace](../benchmark/max-1.0.2/README.md#stop-the-max-server).
- If you have another model loaded, close its session and stop it through its own launcher. These helpers leave unrelated workloads alone.

## First installation

Run the following in Bash from the repository root. The large downloads stay in `~/.local/share/inkling-local`. To use another Linux volume, export `INKLING_HOME` to an absolute path **before** the first step and restore it in later shells. Use a separate directory for the Max experiment.

```bash
python3 -m venv "$HOME/.venvs/inkling-local"
source "$HOME/.venvs/inkling-local/bin/activate"
python -m pip install numpy==2.5.5 huggingface_hub==2.6.0
python recipe/test_recipe.py
python recipe/deploy.py fetch
python recipe/deploy.py merge
python recipe/deploy.py build
python recipe/deploy.py config
python recipe/deploy.py start
```

Look for `Minimal OK, authentication enforced, medium chat OK`. Then [connect Pi or OMP](../clients/README.md) with the server running.

`fetch` retrieves just the public files listed in [sources.json](sources.json), without an account token or remote model code. It verifies files already present.

`merge` requires a new output directory. It verifies both original and adapter hashes, applies the CPU merge and reads the complete result back before publishing it. An existing output is preserved. To check a previous installation use `python recipe/deploy.py verify`. A checksum mismatch stops deployment. Check the original files, NumPy version and BLAS implementation before retrying.

`build` fetches the pinned DUNNO tag and builds a native SM120 image named `inkling-local-dunno:1.0.0`. It also pulls a pinned Python proxy image. `config` validates the upstream Compose configuration without displaying credentials. `start` checks the checkpoint, drafter and image labels, then waits for health and runs the smoke check. The upstream container names `dunno-5090-engine` and `dunno-5090-proxy` and port 8897 must be free.

## Later sessions

From the repository root, reactivate the environment with `source "$HOME/.venvs/inkling-local/bin/activate"`. Restore any custom `INKLING_HOME`. Choose the command for the current state.

| State | Command |
| --- | --- |
| Daily server already running | `python recipe/deploy.py verify && python recipe/deploy.py smoke` |
| Previously installed and stopped with this helper | `python recipe/deploy.py start` |
| Finished coding or switching to another model | `python recipe/deploy.py stop` |

`verify` checks the merged checkpoint and drafter on disk. `smoke` checks the running Compose project, read-only mounts, loopback binding, proxy health, authentication and alias. It requests a short `READY` reply at medium effort and seed 113. A failed reply can leave the containers running. `stop` brings down the `inkling-local` Compose project and preserves the weights. Closing a client leaves the server running, and Docker can restart the containers after a reboot.

## Connect a client safely

The first start creates a random key in `~/.config/inkling-local/api-key` with mode 0600 under a private 0700 directory. This path stays the same even with a custom `INKLING_HOME`. The [client setup](../clients/README.md) covers Linux, WSL and native Windows clients. The profiles read the key at request time. Keep it outside the repository.

Only the proxy publishes a port. The engine stays on the Compose network at port 8899. Keep the API on loopback and use trusted local Docker users. Docker administrators can inspect container environments, including this key. Avoid sharing raw Compose output, environment dumps or container inspections. Model inference is local, while tools invoked by a coding agent may still access files or networks.

## Exactly what runs

| Component | Pinned input or setting |
|---|---|
| Original | [thinkingmachines/Inkling-2-Mini](https://huggingface.co/thinkingmachines/Inkling-2-Mini/tree/fcd43a4241eb71e9f56f5f4d4bb125438cc613d9) |
| Adapter | [harness-hub/Inkling-2-Mini-pi-adapted](https://huggingface.co/harness-hub/Inkling-2-Mini-pi-adapted/tree/4e7750385d9ca0354f6dcdfb0cd58e1ffb30e68c) · PEFT rank 32, alpha 64 |
| Drafter | [incoai/Inkling-2-Mini-DFlash2](https://huggingface.co/incoai/Inkling-2-Mini-DFlash2/tree/4f9088ea66c21f2b99ed657d1941c306b03e84d2) · loaded separately |
| Engine | [lotar/dunno-engine v1.0.0](https://github.com/lotar/dunno-engine/tree/dab1208b3d517b212a08603a6dc5857da0615461) · upstream RTX 5090 Compose, GPU 0, vision enabled |
| Context | 262,144 tokens, proxy compaction at 210,000, four parallel slots, 65,536 server output ceiling |
| Sampling | Temperature 1, top‑p 1, top‑k 0. Clients explicitly request `reasoning_effort: medium`. Engine fallback is `max`. |
| KV and attention | `--kv-cache fp8` with `DUNNO_INKLING2_FULL_KV_BF16=1`, `DUNNO_INKLING2_ATTN_FP8=1`, `DUNNO_INKLING2_ATTN_FP8_TC=1`, `DUNNO_INKLING2_PREFILL_TC=1` |

The adapter changes 96 BF16 attention matrices, four projections in each of 24 physical layers. The formula is `BF16_RNE(FP32(W) + 2 × (B @ A))`. The original mixed NVFP4/MXFP8 expert bytes are copied intact. The expected merged shard SHA‑256 is `f93e47608f67cbf999a71f19692de8fce1e757e5d4d8b5934851b1902abda375`. Do not attach another adapter at runtime.

The [upstream builder](https://github.com/lotar/dunno-engine/blob/dab1208b3d517b212a08603a6dc5857da0615461/scripts/build_cuda.sh) pins TensorFold and the MiaAI-Lab patch series. MiaAI-Lab revision `43aa991` already sets the row cap to 8192. The helper adjusts the staged copy of patch 0068 after upstream checksum validation, removing the duplicate change and restoring the 4096 default. The expected assembled patch label is `98ea11652c2a`. Native CPU compilation and upstream system packages can change the final Docker image ID. Consult each linked project for its license and attribution terms. This repository distributes neither weights nor built images.
