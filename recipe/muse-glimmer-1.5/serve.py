"""Run Meta Muse-Glimmer-1.5-30B (UD-Q4_K_XL + DFlash-2 + Vision + Pi-Agent LoRA) on one RTX 5090. Python 3.11+."""
import argparse
import hashlib
import http.client
import json
import os
from pathlib import Path
import shlex
import socket
import subprocess
import sys

HERE = Path(__file__).resolve().parent
SOURCES = json.loads((HERE / "sources.json").read_bytes())
ALIAS = "muse-glimmer-1.5-30b"
PROVIDER = "muse-llama"
HOST, PORT = "127.0.0.1", 10549
# preset -> (ctx, effort, slots, with_dflash, with_vision, with_lora)
PRESETS = {
    "daily": (131072, "high", 1, True, True, True),
    "xhigh": (131072, "xhigh", 1, True, True, True),
    "swarm": (131072, "high", 4, True, True, True),
    "fast": (131072, "low", 1, True, True, True),
    "long": (262144, "high", 1, True, False, True),
    "stock": (131072, "high", 1, True, True, False),
}


def weights(home, preset):
    _, _, _, with_dflash, with_vision, with_lora = PRESETS[preset]
    plan = [("base", "MUSE_BASE")]
    if with_dflash:
        plan.append(("dflash", "MUSE_BASE"))
    if with_vision:
        plan.append(("vision", "MUSE_BASE"))
    if with_lora:
        plan.append(("adapter", "MUSE_LORA"))
    for group, variable in plan:
        default_dir = home / ("adapter" if group == "adapter" else "base")
        folder = Path(os.environ.get(variable) or default_dir).expanduser().resolve()
        source = SOURCES[group]
        for item in source["files"]:
            yield group, folder, source, item


def check_file(path, item):
    if not path.is_file():
        raise ValueError(f"Missing {path}. Run fetch or check MUSE_BASE and MUSE_LORA.")
    if path.stat().st_size != item["bytes"]:
        raise ValueError(f"Unexpected size for {path}. Expected {item['bytes']} bytes.")
    with path.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != item["sha256"]:
            raise ValueError(f"SHA-256 mismatch for {path}. See sources.json.")


def prepare(home, preset, fetch=False):
    for _, folder, source, item in weights(home, preset):
        path = folder / item["path"]
        if fetch and not path.exists():
            subprocess.run(["hf", "download", source["repo"], item["path"],
                            "--revision", source["revision"], "--local-dir", str(folder)],
                           check=True, env=dict(os.environ, HF_HUB_DISABLE_IMPLICIT_TOKEN="1"))
        print(f"Checking {path.name}", flush=True)
        check_file(path, item)
    print("All required Muse-Glimmer-1.5 files match sources.json.", flush=True)


def command(home, preset):
    ctx, effort, slots, with_dflash, with_vision, with_lora = PRESETS[preset]
    paths = {group: str(folder / item["path"]) for group, folder, _, item in weights(home, preset)}
    argv = [
        os.environ.get("LLAMA_SERVER") or "llama-server",
        "-m", paths["base"], "--alias", ALIAS, "--jinja",
        "--reasoning-effort", effort,
        "-ngl", "999", "-fa", "on", "-ctk", "q8_0", "-ctv", "q8_0",
        "-c", str(ctx), "-np", str(slots),
        "--temp", "1.0", "--top-p", "0.95", "--top-k", "64",
        "--host", HOST, "--port", str(PORT), "--no-webui",
    ]
    if with_dflash:
        argv.extend(["--spec-type", "draft-dflash2", "-md", paths["dflash"], "--spec-draft-n-max", "16"])
    if with_vision:
        argv.extend(["--mmproj", paths["vision"]])
    else:
        argv.append("--no-mmproj")
    if with_lora:
        argv.extend(["--lora", paths["adapter"]])
    return argv


def profile(home, preset):
    ctx, effort, slots, _, with_vision, _ = PRESETS[preset]
    target = home / f"pi-{preset}"
    inputs = ["text", "image"] if with_vision else ["text"]
    per_slot_ctx = ctx // slots
    max_tok = 32768 if (effort == "xhigh" and per_slot_ctx >= 65536) else 16384
    model = dict(id=ALIAS, name="Muse-Glimmer-1.5-30B Pi-Agent v4", contextWindow=per_slot_ctx, maxTokens=max_tok,
                 input=inputs, reasoning=True, cost=dict(input=0, output=0, cacheRead=0, cacheWrite=0))
    provider = dict(baseUrl=f"http://{HOST}:{PORT}/v1", api="openai-completions",
                    apiKey="offline", models=[model],
                    compat=dict(supportsStore=False, supportsDeveloperRole=False,
                                supportsReasoningEffort=True, supportsUsageInStreaming=True))
    settings = dict(enableInstallTelemetry=False, defaultThinkingLevel=effort,
                    defaultProvider=PROVIDER, defaultModel=ALIAS,
                    enabledModels=[f"{PROVIDER}/{ALIAS}"],
                    compaction=dict(enabled=True, reserveTokens=max_tok, keepRecentTokens=20000))
    files = {"models.json": dict(providers={PROVIDER: provider}), "settings.json": settings}
    target.mkdir(mode=0o700, parents=True, exist_ok=False)
    for name, config in files.items():
        with (target / name).open("x", encoding="utf-8", newline="\n") as out:
            json.dump(config, out, indent=2)
            out.write("\n")
    print(f"Pi profile created at {target}")


def request(route, payload=None):
    connection = http.client.HTTPConnection(HOST, PORT, timeout=90)
    try:
        connection.request("POST" if payload else "GET", route, json.dumps(payload) if payload else None,
                           {"Content-Type": "application/json"})
        response = connection.getresponse()
        if response.status != 200:
            raise ValueError(f"{route} returned HTTP {response.status}. Wait for model loading to finish.")
        return json.load(response)
    finally:
        connection.close()


def smoke():
    models = request("/v1/models")
    if ALIAS not in [entry["id"] for entry in models["data"]]:
        raise ValueError("Unexpected server model. Check the alias and port.")
    tool = dict(name="echo_tag", description="Return a label unchanged.",
                parameters=dict(type="object", required=["tag"],
                                properties={"tag": {"type": "string"}}))
    result = request("/v1/chat/completions", dict(
        model=ALIAS, temperature=0, seed=42, max_tokens=512,
        chat_template_kwargs={"reasoning_effort": "low"},
        messages=[{"role": "user", "content": "Call echo_tag once with tag MUSE_OK."}],
        tools=[{"type": "function", "function": tool}], tool_choice="auto"))
    calls = result["choices"][0]["message"].get("tool_calls") or []
    if len(calls) != 1 or calls[0]["function"]["name"] != "echo_tag":
        raise ValueError("Expected one echo_tag proposal. Check --jinja and llama.cpp commit e922afc+.")
    if json.loads(calls[0]["function"]["arguments"]) != {"tag": "MUSE_OK"}:
        raise ValueError("Unexpected echo_tag arguments.")
    print("MUSE_OK | model ID and one tool proposal checked. No tool ran.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("plan", "fetch", "verify", "start", "smoke", "profile"))
    parser.add_argument("--preset", choices=PRESETS, default="daily",
                        help="Serving preset (daily, fast, long, stock).")
    args = parser.parse_args()
    home = Path(os.environ.get("MUSE_HOME") or Path.home() / ".local/share/muse-glimmer-1.5").expanduser()
    try:
        if args.action == "plan":
            print(shlex.join(command(home, args.preset)))
        elif args.action == "profile":
            profile(home, args.preset)
        elif args.action == "smoke":
            smoke()
        elif args.action == "start":
            with socket.socket() as test:
                try:
                    test.bind((HOST, PORT))
                except OSError as error:
                    raise ValueError(f"{HOST}:{PORT} is unavailable. Check your running server first.") from error
            prepare(home, args.preset)
            argv = command(home, args.preset)
            print(f"Starting {ALIAS} on {HOST}:{PORT} ({args.preset}). Stop with Ctrl+C.", flush=True)
            raise SystemExit(subprocess.call(argv))
        else:
            prepare(home, args.preset, fetch=args.action == "fetch")
    except FileExistsError as error:
        parser.error(f"{error.filename} already exists. Reuse the profile or set MUSE_HOME.")
    except (OSError, ValueError, subprocess.CalledProcessError, http.client.HTTPException,
            KeyError, TypeError, IndexError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        raise SystemExit(130)
