"""Comprueba el vocabulario en inglés y su plan de publicación sin usar GitHub."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from scripts import publicar_idioma as publisher


class IdiomaTest(unittest.TestCase):
    def test_pack_is_valid_and_published_once(self):
        raw = publisher.build()
        digest = hashlib.sha256(raw).hexdigest()
        self.assertEqual(publisher.choose([{"tag_name": "ia-lenguaje-v44"}], digest), (1, False))
        release = {"tag_name": "ia-idioma-en-v1", "assets": [
            {"name": publisher.filename(1, digest), "state": "uploaded"}]}
        self.assertEqual(publisher.choose([release], digest), (1, True))
        self.assertEqual(publisher.choose([release], "a" * 64), (2, False))
        with patch.object(publisher, "history", return_value=[release]), \
             patch.object(publisher.subprocess, "run") as call:
            publisher.publish(raw, publisher.REPO, "a" * 40)
            call.assert_not_called()
            publisher.publish(raw + b" ", publisher.REPO, "a" * 40)
            self.assertIn("ia-idioma-en-v2", call.call_args.args[0])
            self.assertIn("--latest=false", call.call_args.args[0])

    def test_broken_pack_is_refused(self):
        data = json.loads(publisher.SOURCE.read_text(encoding="utf-8"))
        for change in ({"format": 2}, {"language": "fr"}, {"weekdays": []},
                       {"numbers": {"one": 0}}, {"parts": {"morning": "x"}}, {"today": [""]}):
            with tempfile.TemporaryDirectory() as folder:
                path = Path(folder) / "en.json"
                path.write_text(json.dumps(dict(data, **change)), encoding="utf-8")
                with self.assertRaises(ValueError):
                    publisher.build(path)


if __name__ == "__main__":
    unittest.main()
