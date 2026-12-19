"""Offline contracts for the Muse-Glimmer-1.5-30B launcher and Pi profile."""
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


class MuseRecipe(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name).resolve()
        overrides = patch.dict(os.environ, {"MUSE_BASE": "", "MUSE_LORA": "", "LLAMA_SERVER": ""})
        overrides.start()
        self.addCleanup(overrides.stop)

    def test_sources_pins(self):
        for preset in serve.PRESETS:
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

    def test_smoke_contract(self):
        models = {"data": [{"id": serve.ALIAS}]}
        call = {"function": {"name": "echo_tag", "arguments": '{"tag":"MUSE_OK"}'}}
        result = {"choices": [{"message": {"tool_calls": [call]}}]}
        with patch.object(serve, "request", side_effect=[models, result]):
            serve.smoke()


if __name__ == "__main__":
    unittest.main()
