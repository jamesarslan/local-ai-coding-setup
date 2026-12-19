"""Offline contracts for the NemoChonk-95B MXFP4_MOE launcher and Pi profile."""
import hashlib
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


class NemoChonkRecipe(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name).resolve()
        overrides = patch.dict(os.environ, {"NEMOCHONK_BASE": "", "LLAMA_SERVER": ""})
        overrides.start()
        self.addCleanup(overrides.stop)

    def test_sources_pins_and_template(self):
        self.assertTrue(serve.TEMPLATE.is_file())
        for preset in serve.PRESETS:
            rows = list(serve.weights(self.root, preset))
            self.assertEqual(len(rows), 3 if preset == "vision" else 2)
            for _, src, item in rows:
                self.assertRegex(src["revision"], "^[0-9a-f]{40}$")
                self.assertRegex(item["sha256"], "^[0-9a-f]{64}$")
                self.assertGreater(item["bytes"], 0)

    def test_server_and_profile_agree(self):
        for preset, (ctx, cache_mib, effort, with_vision) in serve.PRESETS.items():
            argv = serve.command(self.root, preset)

            def flag(key):
                return argv[argv.index(key) + 1]

            self.assertEqual(flag("--host"), "127.0.0.1")
            self.assertEqual(flag("--port"), "10548")
            self.assertEqual(flag("-c"), str(ctx))
            self.assertEqual(flag("--moe-cache-mib"), str(cache_mib))
            self.assertEqual(flag("--reasoning-effort"), effort)
            self.assertIn("-cmoe", argv)
            self.assertIn("--no-webui", argv)
            if with_vision:
                self.assertIn("--mmproj", argv)
            else:
                self.assertIn("--no-mmproj", argv)

            serve.profile(self.root, preset)
            path = self.root / ("pi-" + preset) / "models.json"
            providers = json.loads(path.read_bytes())["providers"]
            self.assertEqual(list(providers), ["nemochonk-llama"])
            model = providers["nemochonk-llama"]["models"][0]
            self.assertEqual((model["id"], model["contextWindow"]), (flag("--alias"), ctx))
            self.assertEqual(model["input"], ["text", "image"] if with_vision else ["text"])

    def test_smoke_contract(self):
        models = {"data": [{"id": serve.ALIAS}]}
        call = {"function": {"name": "echo_tag", "arguments": '{"tag":"NEMO_OK"}'}}
        result = {"choices": [{"message": {"tool_calls": [call]}}]}
        with patch.object(serve, "request", side_effect=[models, result]):
            serve.smoke()


if __name__ == "__main__":
    unittest.main()
