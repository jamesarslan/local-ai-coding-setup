"""Write new Pi and OMP profiles. Keep user accounts and model keys outside them."""
import argparse
import json
import os
from pathlib import Path
import re
import sys

ROOT = Path.home() / ".config" / "inkling-local"
PROVIDER = "dunno-inkling"
ALIAS = "Inkling-2-Mini-Derisked"
SELECTOR = f"{PROVIDER}/{ALIAS}"
ROLES = ("default slow plan task smol tiny memory commit vision web advisor review "
         "reviewer validator orchestrator thinker work secondary judge").split()


def quote_path(path):
    value = path.resolve().as_posix()
    if not re.fullmatch(r"[a-zA-Z0-9_./ :()+-]+", value):
        raise ValueError("Choose paths with plain letters, numbers, spaces or ._/:()+-")
    return '"' + value + '"'


def build(source, distro=None):
    cmd = "!" + quote_path(Path(sys.executable)) + " -I -B " + quote_path(Path(__file__).with_name("key.py"))
    if distro:
        if os.name != "nt" or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*", distro):
            raise ValueError("--wsl-key needs a Windows host and a distribution name")
        cmd += " --wsl-key " + distro
    else:
        cmd += " --key-file " + quote_path(source)
    model = dict(id=ALIAS, name="Inkling-2-Mini + Harness Hub", reasoning=True,
                 input=["text", "image"], contextWindow=262144, maxTokens=32768,
                 cost=dict(input=0, output=0, cacheRead=0, cacheWrite=0))
    server = dict(baseUrl="http://127.0.0.1:8897/v1", api="openai-completions", apiKey=cmd)
    compat = dict(supportsStore=False, supportsDeveloperRole=False, supportsReasoningEffort=True)
    pi = dict(server, compat=compat, models=[model])
    omp = dict(server, models=[dict(model, supportsTools=True,
               compat=dict(compat, supportsStrictMode=False, reasoningContentField="reasoning_content"))])
    preset = dict(defaultThinkingLevel="medium", modelRoles=dict.fromkeys(ROLES, SELECTOR))
    return {
        "pi/models.json": dict(providers={PROVIDER: pi}),
        "pi/settings.json": dict(defaultProvider=PROVIDER, defaultModel=ALIAS, enabledModels=[SELECTOR],
                                 defaultThinkingLevel="medium", enableInstallTelemetry=False),
        "omp/models.yml": dict(providers={PROVIDER: omp}),
        "omp/config.yml": dict(preset, setupVersion=3, modelPresets={"inkling": preset},
                               retry=dict(modelFallback=False, maxRetries=1),
                               startup=dict(checkUpdate=False), telemetry=dict(otlpExportEnabled=False)),
    }


def create(root, files):
    root = root.expanduser().absolute()
    if root.resolve() != root or root.is_symlink():
        raise ValueError("Choose a directory without redirected paths")
    for profile in ("pi", "omp"):
        p = root / profile
        if p.exists() or p.is_symlink():
            raise ValueError(f"{p} already exists. Choose a new --root to preserve it.")
    root.mkdir(exist_ok=True, parents=True, mode=0o700)
    for profile in ("pi", "omp"):
        (root / profile).mkdir(mode=0o700)
    for relative, obj in files.items():
        # JSON is a YAML subset. No YAML dependency is needed for either client.
        with (root / relative).open("x", encoding="utf-8", newline="\n") as dest:
            json.dump(obj, dest, indent=2)
            dest.write("\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--key-file", type=Path, help="Local single-line key or DUNNO Compose environment file")
    group.add_argument("--wsl-key", metavar="DISTRO", help="Read the default key from this WSL distribution")
    args = parser.parse_args()
    keyfile = (args.key_file or ROOT / "api-key").expanduser()
    if not args.wsl_key and not keyfile.is_file():
        parser.error("Missing key file. Start the server recipe first or supply --key-file.")
    try:
        create(args.root, build(keyfile, args.wsl_key))
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
    print("Created Pi and OMP profiles in", args.root)
    print("All", len(ROLES), "OMP roles use", SELECTOR, "at medium effort.")


if __name__ == "__main__":
    main()
