"""Offline contracts for the Muse-Glimmer-1.5-30B launcher and Pi profile."""
import asyncio
import contextlib
import importlib.util
import io
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent


def load(name):
    spec = importlib.util.spec_from_file_location(name, HERE / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


serve = load("serve")
muse_list = load("muse_list")


class MuseRecipe(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name).resolve()
        overrides = patch.dict(os.environ, {"MUSE_BASE": "", "MUSE_LORA": "", "MUSE_VLLM": "", "LLAMA_SERVER": ""})
        overrides.start()
        self.addCleanup(overrides.stop)

    def test_sources_pins(self):
        for field in ("digest", "id"):
            self.assertRegex(serve.SOURCES["vllm"][field], "^sha256:[0-9a-f]{64}$")
        for preset in [*serve.PRESETS, *serve.VLLM_PRESETS]:
            for _, _, src, item in serve.weights(self.root, preset):
                self.assertRegex(src["revision"], "^[0-9a-f]{40}$")
                self.assertRegex(item["sha256"], "^[0-9a-f]{64}$")
                self.assertGreater(item["bytes"], 0)

    def test_server_and_profile_agree(self):
        for preset, (ctx, effort, slots, with_dflash, with_vision, with_lora) in serve.PRESETS.items():
            argv = serve.command(self.root, preset)

            def flag(key):
                return argv[argv.index(key) + 1]

            self.assertEqual(flag("--host"), "127.0.0.1")
            self.assertEqual(flag("--port"), "10549")
            self.assertEqual(flag("-c"), str(ctx))
            self.assertEqual(flag("-np"), str(slots))
            self.assertEqual(flag("--reasoning-effort"), effort)
            if with_dflash:
                self.assertEqual(flag("--spec-type"), "draft-dflash2")
                self.assertEqual(flag("--spec-draft-n-max"), "16")
            if with_vision:
                self.assertIn("--mmproj", argv)
            else:
                self.assertIn("--no-mmproj", argv)
            if with_lora:
                self.assertIn("--lora", argv)
            else:
                self.assertNotIn("--lora", argv)

            serve.profile(self.root, preset)
            path = self.root / ("pi-" + preset) / "models.json"
            providers = json.loads(path.read_bytes())["providers"]
            self.assertEqual(list(providers), ["muse-llama"])
            model = providers["muse-llama"]["models"][0]
            self.assertEqual((model["id"], model["contextWindow"]), (flag("--alias"), ctx // slots))
            self.assertEqual(model["input"], ["text", "image"] if with_vision else ["text"])
            settings = json.loads((self.root / ("pi-" + preset) / "settings.json").read_bytes())
            self.assertGreaterEqual(settings["compaction"]["reserveTokens"], model["maxTokens"])

    def test_agents_server_and_profile_agree(self):
        for preset, (sessions, window, effort, cache) in serve.VLLM_PRESETS.items():
            argv = serve.command(self.root, preset)

            def flag(key):
                return argv[argv.index(key) + 1]

            self.assertEqual(argv[:3], ["docker", "run", "--rm"])
            self.assertEqual(flag("--name"), serve.CONTAINER)
            self.assertIn(f"vllm/vllm-openai:{serve.SOURCES['vllm']['tag']}", argv)
            self.assertEqual(flag("--pull"), "never")
            self.assertEqual((flag("--host"), flag("--port")), ("127.0.0.1", "10549"))
            self.assertEqual(flag("--lora-modules"), f"{serve.ALIAS}=/m/adapter")
            self.assertEqual(json.loads(flag("--speculative-config")),
                             {"method": "dflash", "model": "/m/draft", "num_speculative_tokens": 5})
            self.assertEqual(json.loads(flag("--default-chat-template-kwargs")), {"reasoning_effort": effort})
            # One cache type for all layers. Two types leave too little room beside the drafter.
            self.assertEqual(flag("--kv-cache-dtype"), cache)
            self.assertIn(cache, ("nvfp4", "fp8"))
            self.assertGreaterEqual(int(flag("--max-num-seqs")), sessions)
            self.assertGreaterEqual(int(flag("--max-model-len")), window)
            self.assertLessEqual(sessions * window, 1_400_000)
            self.assertTrue((HERE / "muse_list.py").is_file())
            self.assertEqual(flag("--middleware"), "muse_list.MuseList")

            serve.profile(self.root, preset)
            folder = self.root / ("pi-" + preset)
            providers = json.loads((folder / "models.json").read_bytes())["providers"]
            model = providers["muse-llama"]["models"][0]
            self.assertEqual((model["id"], model["contextWindow"]), (serve.ALIAS, window))
            settings = json.loads((folder / "settings.json").read_bytes())
            self.assertEqual(settings["defaultThinkingLevel"], effort)
            self.assertGreaterEqual(settings["compaction"]["reserveTokens"], model["maxTokens"])

    def test_agents_files_stay_apart(self):
        paths = [folder / item["path"] for _, folder, _, item in serve.weights(self.root, "agents")]
        self.assertEqual(len(set(paths)), len(paths))
        with patch.dict(os.environ, {"MUSE_VLLM": str(self.root / "elsewhere")}):
            for _, folder, _, _ in serve.weights(self.root, "agents"):
                self.assertEqual(folder.parent, self.root / "elsewhere")

    def test_image_must_match(self):
        def docker(argv, **_):
            return subprocess.CompletedProcess(argv, 0, stdout=self.image + "\n")

        with patch.object(serve.subprocess, "run", side_effect=docker) as run, \
                contextlib.redirect_stdout(io.StringIO()):
            self.image = serve.SOURCES["vllm"]["id"]
            serve.prepare_image()
            for self.image in ("", "sha256:" + "0" * 64):
                with self.assertRaises(ValueError):
                    serve.prepare_image()
            self.assertNotIn("pull", [call.args[0][1] for call in run.call_args_list])
            self.image = ""
            with self.assertRaises(ValueError):
                serve.prepare_image(fetch=True)
            self.assertIn(["docker", "pull", f"vllm/vllm-openai@{serve.SOURCES['vllm']['digest']}"],
                          [call.args[0] for call in run.call_args_list])

    def test_interrupt_stops_the_container(self):
        with patch.object(serve.subprocess, "call", side_effect=KeyboardInterrupt), \
                patch.object(serve.subprocess, "run") as run, contextlib.redirect_stdout(io.StringIO()):
            with self.assertRaises(KeyboardInterrupt):
                serve.serve_container(["docker", "run"])
        self.assertEqual(run.call_args.args[0], ["docker", "stop", "-t", "20", serve.CONTAINER])

    def test_model_list(self):
        listing = {"data": [{"id": "muse-base", "max_model_len": 262144, "parent": None},
                            {"id": serve.ALIAS, "max_model_len": None, "parent": "muse-base"}]}

        def get(path):
            sent = []

            async def app(scope, receive, send):
                body = json.dumps(listing).encode() if path == "/v1/models" else b""
                await send({"type": "http.response.start", "status": 200, "headers": []})
                await send({"type": "http.response.body", "body": body})

            async def send(message):
                sent.append(message)

            asyncio.run(muse_list.MuseList(app)({"type": "http", "method": "GET", "path": path}, None, send))
            return sent[1]["body"]

        models = json.loads(get("/v1/models"))["data"]
        self.assertEqual([(m["id"], m["max_model_len"]) for m in models], [(serve.ALIAS, 262144)])
        self.assertEqual(json.loads(get("/health")), {"status": "ok"})
        self.assertEqual(get("/metrics"), b"")

    def test_smoke_contract(self):
        models = {"data": [{"id": serve.ALIAS}]}
        call = {"function": {"name": "echo_tag", "arguments": '{"tag":"MUSE_OK"}'}}
        result = {"choices": [{"message": {"tool_calls": [call]}}]}
        with patch.object(serve, "request", side_effect=[models, result]):
            serve.smoke()


if __name__ == "__main__":
    unittest.main()
