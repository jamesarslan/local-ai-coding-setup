"""Offline contracts for the Qwen4 launcher and the Pi profile."""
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


class Recipe(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name).resolve()
        overrides = patch.dict(os.environ, {"QWEN4_BASE": "", "QWEN4_LORA": "", "LLAMA_SERVER": ""})
        overrides.start()
        self.addCleanup(overrides.stop)

    def test_artifacts_match_study(self):
        study = json.loads((HERE.parents[1] / "results/qwen4-pi-v5/results.json").read_bytes())
        sources = serve.SOURCES
        self.assertEqual(study["engine"], "llama.cpp " + sources["engine"]["build"])
        for name in ("base", "desktop"):
            self.assertEqual(sources[name]["repo"], study["base"]["model"])
            self.assertEqual(sources[name]["revision"], study["base"]["revision"])
            self.assertEqual(len(sources[name]["files"]), 2)
        release = study["adapter"]
        adapter = sources["adapter"]
        self.assertEqual(adapter["repo"], release["hf_repo"])
        self.assertEqual(adapter["revision"], release["hf_revision"])
        self.assertEqual(adapter["files"][0]["path"], release["gguf_file"])
        self.assertEqual(adapter["files"][0]["sha256"], release["gguf_sha256"])
        for preset in serve.PRESETS:
            for _, src, item in serve.weights(self.root, preset):
                self.assertRegex(src["revision"], "^[0-9a-f]{40}$")
                self.assertRegex(item["sha256"], "^[0-9a-f]{64}$")
                self.assertGreater(item["bytes"], 0)

    def test_server_and_client_agree(self):
        expected = {"long": ("UD-IQ4_XS", 262144, 5), "compact": ("UD-IQ4_XS", 131072, 3),
                    "desktop": ("UD-Q4_K_XL", 262144, 5)}
        for preset, (quant, ctx, draft) in expected.items():
            argv = serve.command(self.root, preset)

            def flag(key):
                return argv[argv.index(key) + 1]

            self.assertEqual(Path(flag("-m")).parent.name, quant)
            self.assertTrue(flag("-m").endswith("00001-of-00002.gguf"))
            self.assertEqual(Path(flag("--lora")).name, serve.SOURCES["adapter"]["files"][0]["path"])
            self.assertEqual(flag("--host"), "127.0.0.1")
            self.assertEqual(flag("--port"), "10540")
            self.assertEqual(flag("-c"), str(ctx))
            self.assertEqual(flag("--spec-draft-n-max"), str(draft))
            self.assertEqual(flag("--reasoning-budget"), "3072")
            self.assertEqual(flag("-ot"), "per_layer_token_embd=CPU")
            self.assertEqual(flag("--presence-penalty"), "0.0")
            self.assertEqual(flag("-np"), "1")
            self.assertIn("--no-webui", argv)

            serve.profile(self.root, preset)
            path = self.root / ("pi-" + preset) / "models.json"
            original = path.read_bytes()
            providers = json.loads(original)["providers"]
            self.assertEqual(list(providers), ["qwen4-llama"])
            provider = providers["qwen4-llama"]
            self.assertEqual(provider["baseUrl"], "http://127.0.0.1:10540/v1")
            model = provider["models"][0]
            self.assertEqual((model["id"], model["contextWindow"], model["maxTokens"]),
                             (flag("--alias"), ctx, int(flag("-n"))))
            with self.assertRaises(FileExistsError):
                serve.profile(self.root, preset)
            self.assertEqual(path.read_bytes(), original)

    def test_download_plan_and_integrity(self):
        # Use tiny in-memory receipts so the test runs without hf or any GGUF files.
        fixture = {"repo": "example/shards", "revision": "a" * 40, "files": [
            {"path": "one.gguf", "bytes": 4, "sha256": hashlib.sha256(b"test").hexdigest()}]}
        path = self.root / "one.gguf"

        def fake_download(argv, **kwargs):
            self.assertEqual(argv, ["hf", "download", "example/shards", "one.gguf",
                                    "--revision", "a" * 40, "--local-dir", str(self.root)])
            path.write_bytes(b"test")

        rows = [(self.root, fixture, fixture["files"][0])]
        with patch.object(serve, "weights", return_value=rows), \
                patch.object(serve.subprocess, "run", side_effect=fake_download) as download:
            with self.assertRaisesRegex(ValueError, "Missing"):
                serve.prepare(self.root, "long")
            serve.prepare(self.root, "long", fetch=True)
            serve.prepare(self.root, "long", fetch=True)
            for data, message in [(b"foo", "size"), (b"oops", "SHA-256")]:
                path.write_bytes(data)
                with self.assertRaisesRegex(ValueError, message):
                    serve.prepare(self.root, "long", fetch=True)
                self.assertEqual(path.read_bytes(), data)
            download.assert_called_once()

    def test_tool_proposal(self):
        models = {"data": [{"id": serve.ALIAS}]}
        call = {"function": {"name": "echo_tag", "arguments": '{"tag":"QWEN_OK"}'}}
        result = {"choices": [{"message": {"tool_calls": [call]}}]}
        with patch.object(serve, "request", side_effect=[models, result]):
            serve.smoke()
        call["function"]["arguments"] = '{"tag":"unexpected"}'
        with patch.object(serve, "request", side_effect=[models, result]), self.assertRaises(ValueError):
            serve.smoke()
        with patch.object(serve, "request", return_value={"data": []}), self.assertRaises(ValueError):
            serve.smoke()


if __name__ == "__main__":
    unittest.main(buffer=True)
