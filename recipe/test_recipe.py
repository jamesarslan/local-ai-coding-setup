"""Offline tests, no Docker, weights or external requests."""
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import checkpoint as ck
import deploy
import numpy as np


class Checks(unittest.TestCase):
    def test_rounding(self):
        # Halfway to the next BF16 number, once even and once odd.
        original = np.array([0x3f80, 0x3f81], dtype="<u2").tobytes()
        a = np.array([[1 / 512, 1 / 512]], dtype="<f4")
        b = np.ones((1, 1), dtype="<f4")
        out = ck.project(original, a, b)
        self.assertEqual(list(np.frombuffer(out, "<u2")), [0x3f80, 0x3f82])

    def test_reject_reapplication(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            (path / "merged").mkdir()
            with self.assertRaisesRegex(ValueError, "exists"):
                ck.merge(path)
        self.assertNotEqual(ck.MERGED, ck.SOURCES["original"]["files"][ck.SHARD])

    @unittest.skipUnless(os.name == "posix", "POSIX key protection")
    def test_private_key(self):
        with tempfile.TemporaryDirectory() as tmp:
            key = Path(tmp) / "private/api-key"
            self.assertEqual(deploy.read_key(True, key), deploy.read_key(True, key))
            self.assertEqual(key.stat().st_mode & 0o777, 0o600)
            key.chmod(0o644)
            with self.assertRaises(ValueError):
                deploy.read_key(False, key)

    def test_config(self):
        with patch.dict(os.environ, {"COMPOSE_FILE": "other", "DUNNO_API_KEY": "secret", "TOP_K": "8"}):
            self.assertNotIn("COMPOSE_FILE", deploy.clean_env())
            self.assertNotIn("DUNNO_API_KEY", deploy.clean_env())
            conf = deploy.settings(Path("/tmp/example"))
            self.assertEqual(conf["TOP_K"], "0")
            self.assertEqual(conf["MODEL_DIR"], str(Path("/tmp/example/merged")))

    def test_no_redirect(self):
        with patch("deploy.http.client.HTTPConnection") as factory:
            factory.return_value.getresponse.return_value.status = 302
            with self.assertRaisesRegex(ValueError, "302"):
                deploy.request("/v1/models", "dummy")
            factory.assert_called_once_with("127.0.0.1", 8897, timeout=120)


if __name__ == "__main__":
    unittest.main()
