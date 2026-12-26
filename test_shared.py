import json
import io
import unittest
from pathlib import Path
from carrycheck import check, check_lines


class Interop(unittest.TestCase):
    def test_same_history(self):
        fixture = Path(__file__).with_name("shared.json")
        history = json.loads(fixture.read_text(encoding="utf-8"))
        self.assertEqual(check(history), {
            "ok": False, "steps": 3, "rules": 2, "events": [
                {"step": 1, "rule": 2, "state": "lost"},
                {"step": 2, "rule": 1, "state": "lost"},
                {"step": 3, "rule": 1, "state": "restored"},
                {"step": 3, "rule": 2, "state": "restored"},
            ]})

    def test_surrogates_in_rules_content_and_roles(self):
        for bad in ("\ud800", "\udfff", "a\ud800z"):
            for rule, message in (
                (bad, bad),
                ("ok", "ok" + bad),
                ({"role": bad, "marker": "ok"}, {"role": bad, "content": "ok"}),
            ):
                with self.subTest(value=repr(bad)), self.assertRaises(ValueError):
                    check({"rules": [rule], "snapshots": [[message], [message]]})

    def test_jsonl_invalid_late_scalar(self):
        raw = b'{"rules":["x"]}\n["x"]\n["x"]\n["x\\ud800"]\n'
        with self.assertRaises(ValueError):
            check_lines(io.BytesIO(raw))

    def test_json_decoder_combines_a_valid_pair(self):
        raw = b'{"rules":["\\ud83c\\udf75"]}\n["\\ud83c\\udf75"]\n' + '["🍵"]\n'.encode()
        self.assertTrue(check_lines(io.BytesIO(raw))["ok"])
