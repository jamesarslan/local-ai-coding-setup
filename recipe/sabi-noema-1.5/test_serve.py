"""Offline contracts for the Sabi-Noema-1.5 launcher and Pi profile."""
import importlib.util
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("serve", HERE / "serve.py")
serve = importlib.util.module_from_spec(spec)
spec.loader.exec_module(serve)


class SabiRecipe(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name).resolve()
        overrides = patch.dict(os.environ, {"SABI_BASE": "", "SABI_LORA": "", "LLAMA_SERVER": ""})
        overrides.start()
        self.addCleanup(overrides.stop)

    def test_sources_pins(self):
        for preset in serve.PRESETS:
            for _, _, src, item in serve.weights(self.root, preset):
                self.assertRegex(src["revision"], "^[0-9a-f]{40}$")
                self.assertRegex(item["sha256"], "^[0-9a-f]{64}$")
                self.assertGreater(item["bytes"], 0)

    def test_server_and_profile_agree(self):
        for preset, (base_key, ctx, effort, with_vision) in serve.PRESETS.items():
            argv = serve.command(self.root, preset)

            def flag(key):
                return argv[argv.index(key) + 1]

            self.assertEqual(flag("--host"), "127.0.0.1")
            self.assertEqual(flag("--port"), "10545")
            self.assertEqual(flag("-c"), str(ctx))
            self.assertIn("--lora", argv)
            if with_vision:
                self.assertIn("--mmproj", argv)
            else:
                self.assertIn("--no-mmproj", argv)

            serve.profile(self.root, preset)
            path = self.root / ("pi-" + preset) / "models.json"
            providers = json.loads(path.read_bytes())["providers"]
            self.assertEqual(list(providers), ["sabi-llama"])
            model = providers["sabi-llama"]["models"][0]
            self.assertEqual((model["id"], model["contextWindow"]), (flag("--alias"), ctx))
            self.assertEqual(model["input"], ["text", "image"] if with_vision else ["text"])

    def test_smoke_contract(self):
        models = {"data": [{"id": serve.ALIAS}]}
        call = {"function": {"name": "echo_tag", "arguments": '{"tag":"SABI_OK"}'}}
        result = {"choices": [{"message": {"tool_calls": [call]}}]}
        with patch.object(serve, "request", side_effect=[models, result]):
            serve.smoke()


if __name__ == "__main__":
    unittest.main()
