from __future__ import annotations

import base64
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import agnes_image_bridge as bridge
from PIL import Image


class AgnesBridgeTests(unittest.TestCase):
    def setUp(self):
        registry = patch.object(bridge, "user_credentials", return_value={})
        registry.start()
        self.addCleanup(registry.stop)

    def test_rotated_user_key_overrides_stale_desktop_environment(self):
        with patch.object(bridge.os, "environ", {"agne_api_key": "stale"}), patch.object(bridge, "user_credentials", return_value={"agne_api_key": "rotated"}):
            self.assertEqual(bridge.provider_environment()["AGNES_API_KEY"], "rotated")

    def test_existing_alias_is_forwarded_without_mutating_process(self):
        with patch.object(bridge.os, "environ", {"agne_api_key": "test-alias"}):
            result = bridge.provider_environment()
            self.assertEqual(result["AGNES_API_KEY"], "test-alias")
            self.assertNotIn("AGNES_API_KEY", os.environ)

    def test_canonical_key_has_precedence(self):
        with patch.object(bridge.os, "environ", {"AGNES_API_KEY": "canonical", "agne_api_key": "alias"}):
            self.assertEqual(bridge.provider_environment()["AGNES_API_KEY"], "canonical")

    def test_reference_is_embedded_without_public_upload(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "角色.png"
            Image.new("RGB", (8, 8), "orange").save(path)
            result = bridge.make_params("同一角色，点赞", [path], "2K")
            self.assertEqual(base64.b64decode(result["image"][0].split(",")[1]), path.read_bytes())
            self.assertNotIn("key", result)

    def test_rejects_empty_prompt_and_unsupported_reference(self):
        with self.assertRaises(ValueError):
            bridge.make_params(" ", [], "2K")
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "not-an-image.txt"
            path.write_text("hello")
            with self.assertRaises(ValueError):
                bridge.make_params("hello", [path], "2K")

    def test_generation_uses_one_call_and_preserves_destination(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            prompt = root / "prompt.txt"
            prompt.write_text("A cat waves", encoding="utf-8")
            output = root / "source.png"
            def fake_generate(command, **kwargs):
                params = json.loads(Path(command[-1]).read_text(encoding="utf-8"))
                self.assertNotIn("test-key", json.dumps(params))
                self.assertEqual(kwargs["env"]["AGNES_API_KEY"], "test-key")
                staging = Path(params["out_dir"])
                staging.mkdir()
                Image.new("RGB", (16, 16), "green").save(staging / "result.png")
                return subprocess.CompletedProcess(command, 0, "", "")
            argv = ["bridge", "--prompt-file", str(prompt), "--output", str(output)]
            with patch.object(sys, "argv", argv), patch.object(bridge.os, "environ", {"AGNE_API_KEY": "test-key"}), patch.object(bridge.subprocess, "run", side_effect=fake_generate) as call:
                self.assertEqual(bridge.main(), 0)
                call.assert_called_once()
                original = output.read_bytes()
                with self.assertRaises(ValueError):
                    bridge.main()
                self.assertEqual(output.read_bytes(), original)
                call.assert_called_once()

    def test_provider_failure_is_not_retried(self):
        with tempfile.TemporaryDirectory() as folder:
            prompt = Path(folder) / "prompt.txt"
            prompt.write_text("A cat", encoding="utf-8")
            argv = ["bridge", "--prompt-file", str(prompt), "--output", str(Path(folder) / "source.png")]
            failure = subprocess.CompletedProcess([], 2, "PRICE_CHECK=paid", "")
            with patch.object(sys, "argv", argv), patch.object(bridge.os, "environ", {"agne_api_key": "test-key"}), patch.object(bridge.subprocess, "run", return_value=failure) as call:
                self.assertEqual(bridge.main(), 2)
                call.assert_called_once()


if __name__ == "__main__":
    unittest.main()
