"""Private command source for the local server bearer key. Run only through the clients."""
import argparse
import os
from pathlib import Path
import re
import subprocess
import sys


def key(text):
    text = text.strip()
    if "\n" in text or text.startswith("DUNNO_API_KEY="):
        matches = [v.strip().strip("\"'") for line in text.splitlines()
                   for k, sep, v in [line.partition("=")] if sep and k.strip() == "DUNNO_API_KEY"]
        if len(matches) != 1:
            raise ValueError
        text = matches[0]
    if not re.fullmatch(r"[!-~]{1,2048}", text):
        raise ValueError
    return text


if __name__ == "__main__":
    if sys.stdout.isatty():
        sys.exit("This helper only supplies the clients.")
    parser = argparse.ArgumentParser()
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--key-file", type=Path)
    group.add_argument("--wsl-key")
    args = parser.parse_args()
    try:
        if args.wsl_key:
            if os.name != "nt" or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*", args.wsl_key):
                raise ValueError
            exe = Path(os.environ["SystemRoot"]) / "System32" / "wsl.exe"
            value = subprocess.check_output(
                [str(exe), "-d", args.wsl_key, "--exec", "sh", "-c",
                 'cat "$HOME/.config/inkling-local/api-key"'],
                stderr=subprocess.DEVNULL, timeout=15).decode()
        else:
            value = args.key_file.read_text(encoding="utf-8-sig")
        sys.stdout.write(key(value))
    except (ValueError, OSError, subprocess.SubprocessError):
        sys.exit("Could not read one local DUNNO key.")
