"""Checks the release plan without contacting GitHub."""
import hashlib
from pathlib import Path
import unittest
from unittest.mock import patch
from scripts import publicar_lenguaje as publisher

LANGUAGE = Path(__file__).resolve().parents[2] / "ia/lenguaje.json"


class PublisherTest(unittest.TestCase):
    def test_publisher_is_repeatable(self):
        raw, a, g = publisher.build(Path(LANGUAGE))
        digest = hashlib.sha256(raw).hexdigest()
        self.assertGreaterEqual(a, 3000)
        self.assertGreaterEqual(g, 417)
        self.assertEqual(publisher.choose([{"tag_name": "ia40-datos-v1"}], digest), (44, False))
        release = {"tag_name": "ia-lenguaje-v44", "assets": [
            {"name": publisher.filename(44, digest), "state": "uploaded", "digest": "sha256:"+digest}
        ]}
        self.assertEqual(publisher.choose([release], digest), (44, True))
        self.assertEqual(publisher.choose([release], "a"*64), (45, False))
        with patch.object(publisher, "history", return_value=[release]), \
             patch.object(publisher.subprocess, "run") as call:
            publisher.publish(raw, (a, g), publisher.REPO, "a"*40)
            call.assert_not_called()
            publisher.publish(raw + b"\n", (a, g), publisher.REPO, "a"*40)
            self.assertIn("ia-lenguaje-v45", call.call_args.args[0])
        with self.assertRaises(ValueError):
            publisher.choose([dict(release, draft=True)], digest)

    def test_seed_is_immutable(self):
        import json
        meta = json.loads((publisher.ROOT / 'modelo/paquete.json').read_bytes())
        asset = dict(state='uploaded', size=meta['size'], name=meta['name'],
                     digest="sha256:" + meta['sha256'])
        release = dict(draft=False, prerelease=False, assets=[asset], tag_name=meta['tag'])
        with patch.object(publisher, "history", return_value=[release]), \
             patch.object(publisher.subprocess, "run") as call:
            publisher.seed_model(publisher.REPO, 'd'*40)
            asset['digest'] = "sha256:" + "0"*64
            with self.assertRaises(ValueError):
                publisher.seed_model(publisher.REPO, 'd'*40)
            call.assert_not_called()

    def test_bad_first_copy_never_published(self):
        def damaged(command, **kwargs):
            self.assertEqual(command[0], "curl")
            Path(command[command.index("--output")+1]).write_bytes(b"partial")
        with patch.object(publisher, "history", return_value=[]), \
             patch.object(publisher.subprocess, "run", side_effect=damaged) as call:
            with self.assertRaises(ValueError):
                publisher.seed_model(publisher.REPO, 'd'*40)
            self.assertEqual(call.call_count, 1)

    def test_groups_and_aliases_validate(self):
        import json
        import tempfile
        data = json.loads(LANGUAGE.read_bytes())
        group = next(iter(data['acciones'].values()))
        group[next(iter(group)).upper()] = "otra actividad"
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "duplicado.json"
            path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
            with self.assertRaises(ValueError):
                publisher.build(path)
