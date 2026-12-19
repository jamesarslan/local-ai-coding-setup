"""Run NemoChonk-Nano-95B-A7B-Uncensored (MXFP4_MOE) on one 32 GB RTX 5090 + 64 GB RAM. Python 3.11+."""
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
TEMPLATE = HERE / "nemochonk-pi.jinja"
ALIAS = "nemochonk-95b-a7b"
PROVIDER = "nemochonk-llama"
HOST, PORT = "127.0.0.1", 10548
# preset -> (ctx, moe_cache_mib, effort, with_vision)
PRESETS = {
    "daily": (131072, 23500, "high", False),
    "vision": (131072, 20500, "high", True),
    "compact": (65536, 24500, "high", False),
}


def weights(home, preset):
    _, _, _, with_vision = PRESETS[preset]
    groups = ("base", "vision") if with_vision else ("base",)
    for group in groups:
        folder = Path(os.environ.get("NEMOCHONK_BASE") or home / "base").expanduser().resolve()
        source = SOURCES[group]
        for item in source["files"]:
            yield folder, source, item


def check_file(path, item):
    if not path.is_file():
        raise ValueError(f"Missing {path}. Run fetch or set NEMOCHONK_BASE.")
    if path.stat().st_size != item["bytes"]:
        raise ValueError(f"Unexpected size for {path}. Expected {item['bytes']} bytes.")
    with path.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != item["sha256"]:
            raise ValueError(f"SHA-256 mismatch for {path}. See sources.json.")


def prepare(home, preset, fetch=False):
    for folder, source, item in weights(home, preset):
        path = folder / item["path"]
        if fetch and not path.exists():
            subprocess.run(["hf", "download", source["repo"], item["path"],
                            "--revision", source["revision"], "--local-dir", str(folder)],
                           check=True, env=dict(os.environ, HF_HUB_DISABLE_IMPLICIT_TOKEN="1"))
        print(f"Checking {path.name}", flush=True)
        check_file(path, item)
    print("All required NemoChonk-95B files match sources.json.", flush=True)


def command(home, preset):
    ctx, cache_mib, effort, with_vision = PRESETS[preset]
    files = [str(folder / f["path"]) for folder, _, f in weights(home, preset)]
    first = files[0]
    argv = [
        os.environ.get("LLAMA_SERVER") or "llama-server",
        "-m", first, "--alias", ALIAS,
        "--jinja", "--chat-template-file", str(TEMPLATE),
        "--reasoning-effort", effort,
        "-ngl", "999", "-c", str(ctx), "-np", "1",
        "-b", "2048", "-ub", "1024",
        "-fa", "on", "-ctk", "q8_0", "-ctv", "q8_0",
        "-t", "16", "-tb", "16", "-lm", "none",
        "-cmoe", "--moe-cache-mib", str(cache_mib), "--moe-cache-cpu-share", "0.15",
        "--host", HOST, "--port", str(PORT), "--no-webui",
    ]
    if with_vision:
        argv.extend(["--mmproj", files[2]])
    else:
        argv.append("--no-mmproj")
    return argv


def profile(home, preset):
    ctx, _, effort, with_vision = PRESETS[preset]
    target = home / f"pi-{preset}"
    inputs = ["text", "image"] if with_vision else ["text"]
    model = dict(id=ALIAS, name="NemoChonk-Nano-95B-A7B (MXFP4_MOE)", contextWindow=ctx, maxTokens=16384,
                 input=inputs, reasoning=True, cost=dict(input=0, output=0, cacheRead=0, cacheWrite=0))
    provider = dict(baseUrl=f"http://{HOST}:{PORT}/v1", api="openai-completions",
                    apiKey="offline", models=[model],
                    compat=dict(supportsStore=False, supportsDeveloperRole=False,
                                supportsReasoningEffort=True, supportsUsageInStreaming=True))
    files = {"models.json": dict(providers={PROVIDER: provider}),
             "settings.json": dict(enableInstallTelemetry=False, defaultThinkingLevel=effort,
                                   defaultProvider=PROVIDER, defaultModel=ALIAS,
                                   enabledModels=[f"{PROVIDER}/{ALIAS}"])}
    target.mkdir(mode=0o700, parents=True, exist_ok=False)
    for name, config in files.items():
        with (target / name).open("x", encoding="utf-8", newline="\n") as out:
            json.dump(config, out, indent=2)
            out.write("\n")
    print(f"Pi profile created at {target}")


def request(route, payload=None):
    connection = http.client.HTTPConnection(HOST, PORT, timeout=120)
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
        messages=[{"role": "user", "content": "Call echo_tag once with tag NEMO_OK."}],
        tools=[{"type": "function", "function": tool}], tool_choice="auto"))
    calls = result["choices"][0]["message"].get("tool_calls") or []
    if len(calls) != 1 or calls[0]["function"]["name"] != "echo_tag":
        raise ValueError("Expected one echo_tag proposal. Check --jinja and nemochonk-pi.jinja.")
    if json.loads(calls[0]["function"]["arguments"]) != {"tag": "NEMO_OK"}:
        raise ValueError("Unexpected echo_tag arguments.")
    print("NEMO_OK | model ID and one tool proposal checked. No tool ran.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("plan", "fetch", "verify", "start", "smoke", "profile"))
    parser.add_argument("--preset", choices=PRESETS, default="daily",
                        help="Context & GPU MoE LRU cache preset.")
    args = parser.parse_args()
    home = Path(os.environ.get("NEMOCHONK_HOME") or Path.home() / ".local/share/nemochonk-95b").expanduser()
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
        parser.error(f"{error.filename} already exists. Reuse the profile or set NEMOCHONK_HOME.")
    except (OSError, ValueError, subprocess.CalledProcessError, http.client.HTTPException,
            KeyError, TypeError, IndexError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        raise SystemExit(130)
