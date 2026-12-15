"""Run Qwen4 Pi-Agent v5.0 on a local llama.cpp server. Python 3.11+."""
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

SOURCES = json.loads(Path(__file__).with_name("sources.json").read_bytes())
ALIAS = "qwen4-35b-a3b-pi"
PROVIDER = "qwen4-llama"
HOST, PORT = "127.0.0.1", 10540
PRESETS = {"long": (262144, 5), "compact": (131072, 3), "desktop": (262144, 5)}


def weights(home, preset):
    for group, variable in (("base", "QWEN4_BASE"), ("adapter", "QWEN4_LORA")):
        folder = Path(os.environ.get(variable) or home / group).expanduser().resolve()
        source = SOURCES["desktop" if group == "base" and preset == "desktop" else group]
        for item in source["files"]:
            yield folder, source, item


def check_file(path, item):
    if not path.is_file():
        raise ValueError(f"Missing {path}. Run fetch or check QWEN4_BASE and QWEN4_LORA.")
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
    print("Both base shards and the v5.0 adapter match sources.json.", flush=True)


def command(home, preset):
    ctx, draft = PRESETS[preset]
    first, _, adapter = [str(folder / f["path"]) for folder, _, f in weights(home, preset)]
    return [
        os.environ.get("LLAMA_SERVER") or "llama-server",
        "-m", first, "--lora", adapter, "--alias", ALIAS, "--jinja",
        "-ngl", "99", "-fa", "on", "-ctk", "q8_0", "-ctv", "q8_0",
        "-c", str(ctx), "-np", "1", "-ot", "per_layer_token_embd=CPU",
        "--fit", "on", "-fitt", "2048", "--spec-type", "draft-mtp",
        "--spec-draft-n-max", str(draft), "--temp", "0.6",
        "--top-p", "0.95", "--top-k", "20", "--min-p", "0.0",
        "--presence-penalty", "0.0", "-n", "16384", "--reasoning-budget", "3072",
        "--reasoning-budget-message", "\n\nPlan is ready; closing thinking now to execute directly.",
        "--host", HOST, "--port", str(PORT), "--no-webui", "--no-mmproj",
    ]


def profile(home, preset):
    ctx, _ = PRESETS[preset]
    target = home / f"pi-{preset}"
    model = dict(id=ALIAS, name="Qwen4 Pi-Agent v5.0", contextWindow=ctx, maxTokens=16384,
                 input=["text"], reasoning=True, cost=dict(input=0, output=0, cacheRead=0, cacheWrite=0))
    provider = dict(baseUrl=f"http://{HOST}:{PORT}/v1", api="openai-completions",
                    apiKey="offline", models=[model],
                    compat=dict(supportsStore=False, supportsDeveloperRole=False,
                                supportsReasoningEffort=False, supportsUsageInStreaming=True))
    files = {"models.json": dict(providers={PROVIDER: provider}),
             "settings.json": dict(enableInstallTelemetry=False, defaultThinkingLevel="medium",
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
    # Validate a proposal only. This function never dispatches a tool.
    tool = dict(name="echo_tag", description="Return a label unchanged.",
                parameters=dict(type="object", required=["tag"],
                                properties={"tag": {"type": "string"}}))
    result = request("/v1/chat/completions", dict(
        model=ALIAS, temperature=0, seed=42, max_tokens=768,
        chat_template_kwargs={"enable_thinking": False},
        messages=[{"role": "user", "content": "Call echo_tag once with tag QWEN_OK."}],
        tools=[{"type": "function", "function": tool}], tool_choice="auto"))
    calls = result["choices"][0]["message"].get("tool_calls") or []
    if len(calls) != 1 or calls[0]["function"]["name"] != "echo_tag":
        raise ValueError("Expected one echo_tag proposal. Check the model, --jinja and chat template.")
    if json.loads(calls[0]["function"]["arguments"]) != {"tag": "QWEN_OK"}:
        raise ValueError("Unexpected echo_tag arguments.")
    print("QWEN_OK | model ID and one tool proposal checked. No tool ran.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("plan", "fetch", "verify", "start", "smoke", "profile"))
    parser.add_argument("--preset", choices=PRESETS, default="long",
                        help="Server and Pi context. Select the same preset for start and profile.")
    args = parser.parse_args()
    home = Path(os.environ.get("QWEN4_HOME") or Path.home() / ".local/share/qwen4-pi-v5").expanduser()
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
        parser.error(f"{error.filename} already exists. Reuse the profile or set a new QWEN4_HOME.")
    except (OSError, ValueError, subprocess.CalledProcessError, http.client.HTTPException,
            KeyError, TypeError, IndexError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        raise SystemExit(130)
