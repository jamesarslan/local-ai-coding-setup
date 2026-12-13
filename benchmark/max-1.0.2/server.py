"""Independent DUNNO 1.0.2 Max profile for the public Linux HARD-51 runner."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(REPO / "recipe"))
import checkpoint as ck
from checkpoint import check
from deploy import (BUILD, COMPOSE, PATCH, UPSTREAM, clean_env, local_docker,
                    normalize, output, read_key, request)

PROFILE = json.loads((HERE / "profile.json").read_bytes())
ENV = PROFILE["compose"]
IMAGE = ENV["IMAGE"]
SETTINGS = PROFILE["settings"]
PROJECT = "inkling-hard51-max"
NAMES = [PROJECT + "-" + role for role in ("engine", "proxy")]


def self_test():
    evidence = REPO / "results/hard51-max/evidence/run.json"
    check(SETTINGS == json.loads(evidence.read_bytes())["settings"], "Evidence settings differ")
    models = PROFILE["models"]
    check(models["ink"]["files"][ck.SHARD] == SETTINGS["sha256"]
          and models["draft"]["files"]["model.safetensors"] == SETTINGS["drafter"], "Checkpoint pins")
    check(ENV["REASONING_EFFORT"] == SETTINGS["effort"] == "max"
          and int(ENV["CONTEXT"]) == SETTINGS["context"]
          and int(ENV["CONTEXT_COMPACT_TOKEN_LIMIT"]) == SETTINGS["compact"]
          and int(ENV["PARALLEL"]) == SETTINGS["parallel"]
          and int(ENV["MAX_TOKENS"]) == SETTINGS["max_tokens"]
          and int(ENV["KV_HOST_GIB"]) == SETTINGS["host_gib"]
          and float(ENV["TEMPERATURE"]) == SETTINGS["temperature"], "Serving parameters")
    check(ENV["RING_KV_BF16"] == "1" and ENV["FULL_KV_BF16"] == "0"
          and all(ENV["DUNNO_INKLING2_" + k] == "0" for k in
                  ("ATTN_FP8", "ATTN_FP8_TC", "PREFILL_TC", "PREFILL_TC_FOUROVERSIX")), "B_ring")
    print("Serving profile matches published settings and both weight digests.")


def checkout(src):
    if not src.exists():
        subprocess.run(["git", "-c", "core.autocrlf=false", "clone", "--depth", "1",
                        "--branch", "v1.0.2", UPSTREAM, str(src)], env=clean_env(), check=True)
    check(src.resolve() == src and output("git", "-C", str(src), "rev-parse", "HEAD")
          == SETTINGS["revision"], "Unexpected DUNNO checkout")
    ck.verify(src, PROFILE["source_sha256"])
    for name in ("mini_local.yaml", "host_mini_swe_try_finally.patch"):
        target = src.parent / name
        if not target.exists():
            with target.open("xb") as f:
                f.write((src / "swebench" / name).read_bytes())
        ck.verify(src.parent, {name: PROFILE["source_sha256"]["swebench/" + name]})


def weights(root, download=False):
    for name, spec in PROFILE["models"].items():
        folder = root / name
        check(folder.resolve() == folder, "Unexpected model path")
        if download:
            from huggingface_hub import hf_hub_download
            for file in spec["files"]:
                if not (folder / file).exists():
                    hf_hub_download(spec["repo"], file, revision=spec["revision"],
                                    local_dir=folder, token=False)
        ck.verify(folder, spec["files"])
        print("Verified", spec["repo"], spec["revision"])


def builder(src):
    """Use the recorded normalization after the release verifies its source patches."""
    original = (src / BUILD).read_text()
    anchor = "# Include DUNNO repo attribution files"
    check(original.count(anchor) == 1 and original.count('-j"$(nproc)"') == 4, "Unexpected builder")
    fixed = normalize((src / "patches" / PATCH).read_text())
    check(hashlib.sha256(fixed.encode()).hexdigest() == PROFILE["compat_sha256"], "Patch 0068 changed")
    replacement = 'cp -- "$REPO_ROOT/0068.compat" "$CTX/patches/' + PATCH + '"\n'
    return fixed, original.replace(anchor, replacement + anchor).replace('-j"$(nproc)"', '-j6')


def check_image():
    labels = json.loads(output("docker", "image", "inspect", "-f", "{{json .Config.Labels}}", IMAGE))
    check(labels["dunno.release"] == SETTINGS["release"] and labels["dunno.sm"] == "120"
          and labels["dunno.patches"] == SETTINGS["patches"], "Unexpected image labels")
    print("Engine", output("docker", "image", "inspect", "-f", "{{.Id}}", IMAGE))


def build(src):
    check(not output("git", "-C", str(src), "status", "--porcelain", "--", "patches"), "Changed patches")
    fixed, script = builder(src)
    runner = src / "scripts/build_max.sh"
    for path, data in ((src / "0068.compat", fixed), (runner, script)):
        if not path.exists():
            with path.open("x") as f:
                f.write(data)
        check(path.resolve() == path and path.read_bytes() == data.encode(), "Unexpected build helper")
    env = dict(clean_env(), UPSTREAM_RECIPE_REF=PROFILE["mia_revision"], LC_ALL="C")
    subprocess.run(["bash", str(runner), "--tag", IMAGE, "--sm", "120", "--cpu", "native"],
                   cwd=src, env=env, check=True)
    check_image()
    subprocess.run(["docker", "pull", PROFILE["proxy_image"]], env=clean_env(), check=True)


def compose(root, key, *args):
    src = root / "dunno"
    ck.verify(src, PROFILE["source_sha256"])
    spec = (src / COMPOSE).read_text()
    spec = spec.replace("image: python:3.12-slim", "image: " + PROFILE["proxy_image"])
    spec = spec.replace("container_name: dunno-5090-", "container_name: " + PROJECT + "-")
    spec = spec.replace("restart: unless-stopped", 'restart: "no"')
    env = dict(clean_env(), **ENV, MODEL_DIR=str(root / "ink"), DRAFTER_DIR=str(root / "draft"),
               DUNNO_API_KEY=key)
    cmd = ["docker", "compose", "--project-name", PROJECT, "--env-file", "/dev/null", "-f", "-", *args]
    p = subprocess.run(cmd, input=spec, text=True, cwd=src / "rtx5090", env=env, check=True,
                       stdout=subprocess.PIPE if args[0] == "config" else None)
    if args[0] == "config":
        validate_plan(json.loads(p.stdout))


def validate_plan(plan):
    engine, proxy = (plan["services"]["dunno-" + role] for role in ("engine", "proxy"))
    check([s["container_name"] for s in (engine, proxy)] == NAMES
          and engine["image"] == IMAGE and proxy["image"] == PROFILE["proxy_image"]
          and engine["restart"] == proxy["restart"] == "no", "Unexpected services")
    port, = proxy["ports"]
    check(not engine.get("ports") and port["host_ip"] == "127.0.0.1"
          and str(port["published"]) == str(port["target"]) == "8897", "Unexpected network binding")
    args = engine["command"]
    for flag, value in (("--reasoning-effort", "max"), ("--kv-cache", "fp8"), ("--parallel", "4"),
                        ("--max-tokens", "65536"), ("--context", "262144"), ("--temperature", "1.0"),
                        ("--top-p", "1.0"), ("--top-k", "0"), ("--name", ENV["SERVED_NAME"])):
        check(args[args.index(flag) + 1] == value, flag)
    ee, pe = engine["environment"], proxy["environment"]
    check("--thinking" in args and "--vision" in args and not ee.get("DUNNO_INKLING2_ANSWER_TEMP"),
          "Unexpected engine toggles")
    for option in ("KV_HOST_GIB", "FULL_KV_BF16", "RING_KV_BF16", "ATTN_FP8", "ATTN_FP8_TC",
                   "PREFILL_TC", "PREFILL_TC_FOUROVERSIX"):
        k = "DUNNO_INKLING2_" + option
        check(ee[k] == ENV.get(option, ENV.get(k)), k)
    for k in ("PROXY_MINIMAL_MODE", "CONTEXT_COMPACT", "CONTEXT_COMPACT_TOKEN_LIMIT",
              "DUNNO_COMPACT_MIN_YIELD_CHARS", "DUNNO_COMPACT_STRUCTURED", "DUNNO_COMPACT_DELETE_ONLY",
              "DUNNO_SMALL_CAP_THINK_GUARD", "MIN_P_BV_GUARD", "BV_SAFE_TOP_K", "ALLOW_ARBITER", "LOOP_GUARD"):
        check(pe[k] == ENV[k], k)
    print("Validated Compose plan for DUNNO 1.0.2 Minimal on loopback.")


def check_service(root, key):
    engine, proxy = NAMES
    for container in NAMES:
        owner = output("docker", "inspect", "-f", '{{index .Config.Labels "com.docker.compose.project"}}', container)
        check(owner == PROJECT, "Unexpected container owner")
    check(output("docker", "port", proxy, "8897/tcp") == "127.0.0.1:8897", "Unexpected proxy port")
    check(output("docker", "inspect", "-f", "{{.Image}}", engine)
          == output("docker", "image", "inspect", "-f", "{{.Id}}", IMAGE), "Engine image changed")
    mounts = json.loads(output("docker", "inspect", "-f", "{{json .Mounts}}", engine))
    for name, file in (("ink", ck.SHARD), ("draft", "model.safetensors")):
        dest = "/models/" + name
        mount, = [v for v in mounts if v["Destination"] == dest]
        check(not mount["RW"], "Writable model directory")
        if mount["Source"] != str(root / name):
            digest = output("docker", "exec", engine, "sha256sum", dest + "/" + file).split()[0]
            check(digest == PROFILE["models"][name]["files"][file], "Unexpected translated WSL mount")
    health = request("/health")
    check(health.get("status") == "ok" and health.get("release") == SETTINGS["release"]
          and health.get("proxy_minimal_mode") is True and health.get("compact_structured") is True
          and not health.get("compact_delete_only") and health.get("context_compact_token_limit") == 210000,
          "Unexpected proxy mode")
    request("/v1/models", expected=401)
    check(ENV["SERVED_NAME"] in [v["id"] for v in request("/v1/models", key)["data"]], "Wrong alias")
    print("Checked engine, mounts, proxy and model list. No inference requested.")


def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["self-test", "source", "weights", "build", "config", "start", "check", "stop"])
    action = parser.parse_args().action
    if action == "self-test":
        return self_test()
    root = Path(os.environ["HARD51_HOME"])
    check(sys.platform == "linux" and root.is_absolute() and root.is_dir() and root.resolve() == root
          and not root.is_relative_to(REPO) and root.stat().st_uid == os.getuid()
          and root.stat().st_mode & 0o077 == 0, "Use a private Linux workspace outside this repository")
    if action == "source":
        checkout(root / "dunno")
        builder(root / "dunno")
        print("Pinned DUNNO checkout and both agent templates verified.")
        return
    if action == "weights":
        return weights(root, download=True)
    local_docker()
    if action == "build":
        checkout(root / "dunno")
        return build(root / "dunno")
    if action == "stop":
        return compose(root, "unused", "down")
    compose(root, "unused", "config", "--format", "json")
    if action == "config":
        return
    check_image()
    weights(root)
    check(Path(os.environ["HARD51_KEY_FILE"]) == root / "api-key", "Set HARD51_KEY_FILE to $HARD51_HOME/api-key")
    key = read_key(create=action == "start", path=root / "api-key")
    if action == "start":
        for name in NAMES:
            check(not output("docker", "ps", "-aq", "--filter", f"name=^/{name}$"), "Container exists. Use check.")
        compose(root, key, "up", "--detach", "--pull", "never", "--wait", "--wait-timeout", "360")
    check_service(root, key)


if __name__ == "__main__":
    main()
