"""Adapt DUNNO v1.0.2's pinned Harbor helpers to mini-SWE-agent DockerEnvironment."""

import hashlib
import os
from pathlib import Path
import re
import shlex
import threading
import time
from types import SimpleNamespace
from typing import Any


_PATCH = Path(os.environ["HARD51_HOME"]) / "host_mini_swe_try_finally.patch"
PATCH_SHA256 = "423c394de2f63fe8ae7ec6177eb43cc9f306c233e430f30afb434deed4b9500a"


def _helpers(raw: bytes):
    # Authenticate the same bytes from which the definitions will be loaded.
    # The contiguous top-level helpers are in hunk 2, before the Harbor class.
    if hashlib.sha256(raw).hexdigest() != PATCH_SHA256:
        raise ValueError("Unexpected DUNNO v1.0.2 host patch digest")
    lines = raw.decode("utf-8").splitlines()
    start = lines.index(' _MARKER = "COMPLETE_TASK_AND_SUBMIT_FINAL_OUTPUT"')
    stop = lines.index(" class HarborSandboxEnvironment:", start)
    if not all(line.startswith((" ", "+")) for line in lines[start:stop]):
        raise ValueError("Unexpected DUNNO helper hunk")
    source = "\n".join(line[1:] for line in lines[start:stop])
    namespace = {"Any": Any, "re": re, "shlex": shlex, "__name__": "dunno_102_hygiene"}
    exec(compile(source, str(_PATCH), "exec"), namespace)
    names = ("_has_unquoted_pipe", "_wrap_pipestatus_command", "_parse_pipestatus_output",
             "_StallBreaker", "_build_quiesced_diff_capture_cmd")
    return SimpleNamespace(**{name: namespace[name] for name in names})


_DUNNO = _helpers(_PATCH.read_bytes())


def capture_command() -> str:
    """Run inside the task container only. Keep stdout (patch) separate from stderr."""
    return _DUNNO._build_quiesced_diff_capture_cmd("/app")


def make_environment(BaseDockerEnvironment, seconds: int):
    """Return a subclass. The observation clock uses the soft agent budget in seconds."""
    if type(seconds) is not int or seconds <= 0:
        raise ValueError("Expected a positive whole number of seconds")

    class Environment(BaseDockerEnvironment):
        def __init__(self, *args, clock=None, **kwargs):
            super().__init__(*args, **kwargs)
            self.tools = self.errors = self.warnings = 0
            self.pipelines = self.pipeline_failures = 0
            self._cancelled = threading.Event()
            self._clock = clock or time.monotonic
            self._started_at = float(self._clock())
            self._stall_breaker = _DUNNO._StallBreaker()

        @property
        def stall_warnings(self):
            return self.warnings

        def cancel(self):
            self._cancelled.set()

        def execute(self, action, *args, **kwargs):
            if self._cancelled.is_set():
                raise RuntimeError("DockerEnvironment cancelled")
            raw = action.get("command", "")
            start = float(self._clock())
            piped = _DUNNO._has_unquoted_pipe(raw)
            if piped:
                # The agent's transcript must retain its unmodified command.
                action = {**action, "command": _DUNNO._wrap_pipestatus_command(raw)}
                self.pipelines += 1
            self.tools += 1
            # Submission is an exception raised by mini-SWE-agent. Count the
            # submission action and let its normal termination propagate.
            output = super().execute(action, *args, **kwargs)
            if self._cancelled.is_set():
                raise RuntimeError("DockerEnvironment cancelled")
            if piped and isinstance(output.get("output"), str):
                clean, rc, first = _DUNNO._parse_pipestatus_output(
                    output["output"], int(output.get("returncode", 0))
                )
                output.update(output=clean, returncode=rc)
                if first is not None:
                    output["pipeline_rc"] = first
                    self.pipeline_failures += int(first != 0)
            self.errors += int(output.get("returncode") != 0)
            elapsed = max(0.0, float(self._clock()) - self._started_at)
            output["seconds_left"] = max(0, int(seconds - elapsed))
            warning = self._stall_breaker.observe(
                raw, output, elapsed_s=max(0.0, float(self._clock()) - start)
            )
            if warning:
                self.warnings += 1
                output["stall_warning"] = warning
            return output

    return Environment
