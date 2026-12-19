"""Run Sabi-Noema-1.5 (27B LoopRes R=2) + Pi-Agent LoRA on one RTX 5090. Python 3.11+."""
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
ALIAS = "sabi-noema-1.5-pi"
PROVIDER = "sabi-llama"
HOST, PORT = "127.0.0.1", 10545
# preset -> (base_key, ctx, effort, with_vision)
PRESETS = {
    "daily": ("base", 131072, "high", True),
    "fast": ("base", 65536, "low", False),
    "q8": ("q8", 65536, "high", False),
}


def weights(home, preset):
    base_key, _, _, with_vision = PRESETS[preset]
    plan = [(base_key, "SABI_BASE"), ("adapter", "SABI_LORA")]
    if with_vision:
        plan.append(("vision", "SABI_BASE"))
    for group, variable in plan:
        default_dir = home / ("adapter" if group == "adapter" else "base")
        folder = Path(os.environ.get(variable) or default_dir).expanduser().resolve()
        source = SOURCES[group]
        for item in source["files"]:
            yield group, folder, source, item


def check_file(path, item):
    if not path.is_file():
        raise ValueError(f"Missing {path}. Run fetch or check SABI_BASE and SABI_LORA.")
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
    print("All required Sabi-Noema-1.5 files match sources.json.", flush=True)


def command(home, preset):
    base_key, ctx, effort, with_vision = PRESETS[preset]
    paths = {group: str(folder / item["path"]) for group, folder, _, item in weights(home, preset)}
    argv = [
        os.environ.get("LLAMA_SERVER") or "llama-server",
        "-m", paths[base_key], "--lora", paths["adapter"],
        "--alias", ALIAS, "--jinja",
        "-ngl", "999", "-fa", "on", "-ctk", "q8_0", "-ctv", "q8_0",
        "-c", str(ctx), "-np", "1",
        "--temp", "0.7", "--top-p", "0.95", "--top-k", "40",
        "--host", HOST, "--port", str(PORT), "--no-webui",
    ]
    if with_vision:
        argv.extend(["--mmproj", paths["vision"]])
    else:
        argv.append("--no-mmproj")
    return argv


def profile(home, preset):
    _, ctx, effort, with_vision = PRESETS[preset]
    target = home / f"pi-{preset}"
    inputs = ["text", "image"] if with_vision else ["text"]
    model = dict(id=ALIAS, name="Sabi-Noema-1.5 Pi-Agent", contextWindow=ctx, maxTokens=16384,
                 input=inputs, reasoning=True, cost=dict(input=0, output=0, cacheRead=0, cacheWrite=0))
    provider = dict(baseUrl=f"http://{HOST}:{PORT}/v1", api="openai-completions",
                    apiKey="offline", models=[model],
                    compat=dict(supportsStore=False, supportsDeveloperRole=False,
                                supportsReasoningEffort=False, supportsUsageInStreaming=True))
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
        chat_template_kwargs={"enable_thinking": False},
        messages=[{"role": "user", "content": "Call echo_tag once with tag SABI_OK."}],
        tools=[{"type": "function", "function": tool}], tool_choice="auto"))
    calls = result["choices"][0]["message"].get("tool_calls") or []
    if len(calls) != 1 or calls[0]["function"]["name"] != "echo_tag":
        raise ValueError("Expected one echo_tag proposal. Check --jinja and base GGUF.")
    if json.loads(calls[0]["function"]["arguments"]) != {"tag": "SABI_OK"}:
        raise ValueError("Unexpected echo_tag arguments.")
    print("SABI_OK | model ID and one tool proposal checked. No tool ran.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("plan", "fetch", "verify", "start", "smoke", "profile"))
    parser.add_argument("--preset", choices=PRESETS, default="daily",
                        help="Serving preset (daily, fast, q8).")
    args = parser.parse_args()
    home = Path(os.environ.get("SABI_HOME") or Path.home() / ".local/share/sabi-noema-1.5").expanduser()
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
        parser.error(f"{error.filename} already exists. Reuse the profile or set SABI_HOME.")
    except (OSError, ValueError, subprocess.CalledProcessError, http.client.HTTPException,
            KeyError, TypeError, IndexError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        raise SystemExit(130)
