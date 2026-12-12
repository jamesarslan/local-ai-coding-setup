"""One local RTX 5090, Linux or WSL2. Run python recipe/deploy.py --help."""
import argparse
import http.client
import json
import os
from pathlib import Path
import re
import secrets
import stat
import subprocess
import sys

import checkpoint as ck
from checkpoint import check

COMMIT = "dab1208b3d517b212a08603a6dc5857da0615461"
UPSTREAM = "https://github.com/lotar/dunno-engine.git"
ENGINE = "inkling-local-dunno:1.0.0"
PROXY = "python@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016"
ALIAS = "Inkling-2-Mini-Derisked"
KEY = Path.home() / ".config/inkling-local/api-key"
PATCH = "0068-v6j-prompt-rows-dynamic.patch"
COMPOSE = "rtx5090/docker-compose.yml"
BUILD = "scripts/build_cuda.sh"
PINS = {
    COMPOSE: "a9b4f52d732e7a889308e8b1d58d41930f6927e5735344263f5e655cca84a2f4",
    "proxy/dunno_proxy.py": "304da5063421d01496d9963878d2bab6eeeaf5c107ce4ecaa2329eafa649b3e2",
    "VERSION": "59854984853104df5c353e2f681a15fc7924742f9a2e468c29af248dce45ce03",
    "patches/" + PATCH: "c8b890d11e4f988e540b13cdf8b6c4923b6b9c31002a76008af5ef15738f4ed1",
    BUILD: "6b0f6db991d2bf9a7c76437689e220966fd7bbe3da9a115cb2e215bcd80b27cf",
}


def normalize(text):
    """MiaAI 43aa991 already raises both prompt row constants to 8192."""
    first = text.index("@@ -650,7 +656,7 @@")
    last = text.index("diff --git ", first)
    check("prompt_rows_max = 8192" in text[first:last], "Unexpected patch 0068")
    lines = (text[:first] + text[last:]).splitlines(keepends=True)
    index = lines.index(" pub const prompt_rows = 4096;\n")
    lines[index] = "+pub const prompt_rows = 4096;\n"
    lines.insert(index - 1, "-pub const prompt_rows = 8192;\n")
    return "".join(lines)


def clean_env():
    return {k: os.environ[k] for k in ("PATH", "HOME", "XDG_RUNTIME_DIR", "USER") if k in os.environ}


def output(*args):
    return subprocess.check_output(args, text=True, env=clean_env()).strip()


def local_docker():
    endpoint = output("docker", "context", "inspect", "--format", "{{.Endpoints.docker.Host}}")
    check(endpoint.startswith("unix://"), "Use a local Linux Docker socket")


def check_image():
    labels = json.loads(output("docker", "image", "inspect", "-f", "{{json .Config.Labels}}", ENGINE))
    for label, value in (("release", "1.0.0"), ("patches", "98ea11652c2a"), ("sm", "120")):
        check(labels.get("dunno." + label) == value, "Different DUNNO " + label)


def build(root):
    src = root / "dunno"
    if not src.exists():
        subprocess.run(["git", "-c", "core.autocrlf=false", "clone", "--depth", "1",
                        "--branch", "v1.0.0", UPSTREAM, str(src)], check=True, env=clean_env())
    check(output("git", "-C", str(src), "rev-parse", "HEAD") == COMMIT, "Unexpected engine revision")
    ck.verify(src, PINS)
    # Keep upstream files and the upstream SHA256SUMS verification intact.
    # Replace only the staged copy of 0068 after the builder checks the inputs.
    original = (src / BUILD).read_text()
    anchor = "# Include DUNNO repo attribution files"
    check(original.count(anchor) == 1, "Unexpected builder")
    command = 'cp -- "$REPO_ROOT/0068.compat" "$CTX/patches/' + PATCH + '"\n'
    fixed = normalize((src / "patches" / PATCH).read_text())
    runner = src / "scripts/build_inkling_local.sh"
    for path, content in ((src / "0068.compat", fixed), (runner, original.replace(anchor, command + anchor))):
        if path.exists():
            check(path.read_bytes() == content.encode(), "Unexpected existing build helper")
        else:
            with path.open("x") as f:
                f.write(content)
    subprocess.run(["bash", str(runner), "--tag", ENGINE, "--sm", "120", "--cpu", "native"],
                   cwd=src, env=clean_env(), check=True)
    check_image()
    subprocess.run(["docker", "pull", PROXY], env=clean_env(), check=True)
    print("Record this local image ID", output("docker", "image", "inspect", "-f", "{{.Id}}", ENGINE))


def read_key(create=False, path=KEY):
    if create:
        path.parent.mkdir(parents=True, mode=0o700, exist_ok=True)
    check(path.parent.stat().st_uid == os.getuid() and path.parent.stat().st_mode & 0o077 == 0,
          "The private key directory must belong to you with mode 0700")
    if create and not os.path.lexists(path):
        with os.fdopen(os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600), "w") as f:
            f.write(secrets.token_hex(32) + "\n")
    info = path.lstat()
    check(stat.S_ISREG(info.st_mode) and info.st_uid == os.getuid() and
          info.st_mode & 0o077 == 0 and info.st_nlink == 1, "Unsafe API key file")
    key = path.read_text().strip()
    check(re.fullmatch("[a-f0-9]{64}", key), "Expected a generated 256-bit hex key")
    return key


def settings(root):
    return dict(IMAGE=ENGINE, GPU_ID="0", MODEL_DIR=str(root / "merged"), DRAFTER_DIR=str(root / "draft"),
                SERVED_NAME=ALIAS, PROXY_PORT="8897", CONTEXT="262144", PARALLEL="4", MAX_TOKENS="65536",
                KV_HOST_GIB="28", KV_DTYPE="fp8", FULL_KV_BF16="1", DUNNO_INKLING2_ATTN_FP8="1",
                DUNNO_INKLING2_ATTN_FP8_TC="1", DUNNO_INKLING2_PREFILL_TC="1", REASONING_EFFORT="max",
                TEMPERATURE="1.0", TOP_K="0", TOP_P="1.0", PROXY_MINIMAL_MODE="1", CONTEXT_COMPACT="1",
                CONTEXT_COMPACT_TOKEN_LIMIT="210000", ENGINE_HAS_0079="1")


def compose(root, key, *args):
    src = root / "dunno"
    ck.verify(src, {name: PINS[name] for name in (COMPOSE, "VERSION", "proxy/dunno_proxy.py")})
    spec = (src / COMPOSE).read_text().replace("image: python:3.12-slim", "image: " + PROXY)
    # Compose receives the secret via process environment. Never print its
    # interpolated config, or let a shell .env file override the deployment.
    env = dict(clean_env(), **settings(root), DUNNO_API_KEY=key)
    cmd = ["docker", "compose", "--project-name", "inkling-local", "--env-file", "/dev/null",
           "-f", "-", *args]
    subprocess.run(cmd, input=spec, text=True, cwd=src / "rtx5090", env=env, check=True)


def request(path, key=None, body=None, expected=200):
    conn = http.client.HTTPConnection("127.0.0.1", 8897, timeout=120)
    try:
        headers = {"Content-Type": "application/json"}
        if key:
            headers["Authorization"] = "Bearer " + key
        conn.request("POST" if body else "GET", path, json.dumps(body) if body else None, headers)
        reply = conn.getresponse()
        check(reply.status == expected, f"{path} returned {reply.status}, expected {expected}")
        return json.loads(reply.read(1 << 20))
    finally:
        conn.close()


def smoke(root, key):
    # Check the owner, published port and real model mounts before sending the key.
    for role in ("engine", "proxy"):
        container = "dunno-5090-" + role
        owner = output("docker", "inspect", "-f", '{{index .Config.Labels "com.docker.compose.project"}}', container)
        check(owner == "inkling-local", "Different service owns the container name")
    check(output("docker", "port", "dunno-5090-proxy", "8897/tcp") == "127.0.0.1:8897",
          "Unexpected proxy binding")
    mounts = json.loads(output("docker", "inspect", "-f", "{{json .Mounts}}", "dunno-5090-engine"))
    for target, name in (("ink", "merged"), ("draft", "draft")):
        checked = [x for x in mounts if x["Destination"] == "/models/" + target]
        check(len(checked) == 1 and not checked[0]["RW"], "Missing read-only mount")
        # Docker Desktop can translate WSL mount paths to internal IDs.
        if checked[0]["Source"] != str(root / name):
            check(checked[0]["Source"].startswith("/run/desktop/mnt/host/wsl/"), "Wrong model mount")
            file = ck.SHARD if name == "merged" else "model.safetensors"
            sha = ck.MERGED if name == "merged" else ck.SOURCES["draft"]["files"][file]
            actual = output("docker", "exec", "dunno-5090-engine", "sha256sum", f"/models/{target}/{file}")
            check(actual.split()[0] == sha, "Unexpected WSL mount content")
    health = request("/health")
    check(health.get("service") == "dunno-proxy" and health.get("profile") == "5090"
          and health.get("proxy_minimal_mode") is True and health.get("context_compact_token_limit") == 210000,
          "Wrong proxy profile")
    request("/v1/models", expected=401)
    check(ALIAS in [x["id"] for x in request("/v1/models", key)["data"]], "Alias not served")
    payload = dict(model=ALIAS, messages=[dict(role="user", content="Reply with the single word READY.")],
                   temperature=1.0, top_p=1.0, top_k=0, seed=113, reasoning_effort="medium", max_tokens=2048)
    reply = request("/v1/chat/completions", key, payload)["choices"][0]["message"]
    check("READY" in (reply.get("content") or "").upper(), "Expected READY in the answer")
    print("Minimal OK, authentication enforced, medium chat OK")
    print("http://127.0.0.1:8897/v1", ALIAS)


def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["fetch", "merge", "verify", "build", "config", "start", "smoke", "stop"])
    args = parser.parse_args()
    root = Path(os.getenv("INKLING_HOME", "~/.local/share/inkling-local")).expanduser().resolve()
    root.mkdir(exist_ok=True, parents=True)
    action = args.action
    if action == "fetch":
        return ck.fetch(root)
    if action == "merge":
        return ck.merge(root)
    check(sys.platform == "linux", "Run the Docker steps in Linux or WSL2")
    if action in ("verify", "start"):
        ck.verify(root / "merged", ck.FILES)
        ck.verify(root / "draft", ck.SOURCES["draft"]["files"])
        print("Verified Harness Hub checkpoint and DFlash2", ck.MERGED)
        if action == "verify":
            return
    local_docker()
    if action == "build":
        return build(root)
    if action == "config":
        compose(root, "dummy-for-validation", "config", "--quiet")
        print(json.dumps(settings(root), indent=2))
        return
    if action == "stop":
        return compose(root, "unused-for-down", "down")
    key = read_key(create=action == "start")
    if action == "start":
        check_image()
        for name in ("engine", "proxy"):
            check(not output("docker", "ps", "-aq", "--filter", f"name=^/dunno-5090-{name}$"),
                  "A DUNNO container already exists. Use smoke for an existing deployment.")
        compose(root, key, "up", "--detach", "--pull", "never", "--wait", "--wait-timeout", "300")
    smoke(root, key)


if __name__ == "__main__":
    main()
