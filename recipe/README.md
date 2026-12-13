# Serve Inkling with Harness Hub on one RTX 5090

This is the everyday Pi and OMP setup. For the **40/51** experiment use the [Derisked and DUNNO 1.0.2 Max recipe](../benchmark/max-1.0.2/README.md) in a separate workspace.

The server runs **original Inkling‑2‑Mini with the Harness Hub Pi adapter merged once**, plus a separate DFlash2 drafter. DUNNO 1.0.0 Minimal exposes an OpenAI-compatible API at `http://127.0.0.1:8897/v1`. Its historical model ID is `Inkling-2-Mini-Derisked`. That string is a compatibility alias. The checkpoint identity comes from the mounted files and SHA‑256.

## What to have ready

Use an x86‑64 Linux shell or a WSL2 Linux distribution with a local Docker Engine, Compose v2, NVIDIA GPU access, Git, Bash and Python 3.12–3.14 with venv. On Windows, enable GPU support and Docker Desktop integration for the distribution. Run the server steps **inside that distribution** as the same user throughout. Use its Linux filesystem for the files and key.

Plan for a 32 GB RTX 5090, a driver compatible with the upstream CUDA 13.3.1 build, at least 64 GB host RAM and sufficient VM memory for **28 GiB of host KV** plus the system and build. Allow roughly 42 GB for the two model copies and drafter, plus Docker images, download cache and build space. Start with about 100 GB free. Stop competing GPU workloads yourself. This recipe leaves other services alone.

## Install and start

From the repository root, run these commands in Bash. The first three setup stages use the internet for public downloads and container builds. The large files stay outside this checkout.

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

`fetch` retrieves just the files listed in [sources.json](sources.json), without an account token or remote model code. The default root is `~/.local/share/inkling-local`. To place it on another Linux volume, export `INKLING_HOME` to an absolute path before running any steps, and use that setting for subsequent commands.

`merge` requires a new output directory. It verifies both original and adapter hashes, applies the CPU merge and reads the complete result back before publishing it. An existing output is preserved. To check a previous installation use `python recipe/deploy.py verify`. A checksum mismatch stops deployment. Check the original files, NumPy version and BLAS implementation before retrying.

`build` fetches the pinned DUNNO tag and builds a native SM120 image named `inkling-local-dunno:1.0.0`. It also pulls a pinned Python proxy image. `config` validates the upstream Compose configuration without displaying credentials. `start` checks the checkpoint, drafter and image labels, then waits for health and runs the smoke check. The upstream container names `dunno-5090-engine` and `dunno-5090-proxy` and port 8897 must be free.

```bash
# Later, in the same environment
python recipe/deploy.py smoke
python recipe/deploy.py stop
```

The smoke check inspects the read-only mounts, loopback binding and proxy health, expects HTTP 401 without a key, checks the authenticated model list, and asks for READY with medium effort and seed 113. If startup succeeds but the answer check fails, the server can still be running. Use `stop` to bring down the `inkling-local` Compose project. The upstream restart policy can restart containers after Docker restarts.

## Connect a client safely

The first start creates a random key in `~/.config/inkling-local/api-key` with mode 0600 under a private 0700 directory. Keep it outside the repository. The client profiles read the key at request time. Run `python clients/init.py` in the same Linux account or run `python clients/init.py --wsl-key Ubuntu` on Windows, substituting your distribution's name. See [client setup](../clients/).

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
