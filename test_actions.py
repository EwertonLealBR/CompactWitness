import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest

from check_actions import audit, main

sample = Path(__file__).with_name("actions.json")


class Actions(unittest.TestCase):
    def setUp(self):
        self.d = json.loads(sample.read_text(encoding="utf-8"))
        self.frames = self.d["frames"]

    def test_preserved_text_wrong_action_then_recovery(self):
        result = audit(self.d, 2)
        self.assertFalse(result["ok"])
        self.assertTrue(result["text"]["ok"])
        self.assertEqual(result["unexpected_calls_at"], [1])

    def test_correct_action_lost_text(self):
        self.frames[1]["calls"] = self.d["expected"]
        self.frames[1]["messages"] = []
        result = audit(self.d, 2)
        self.assertFalse(result["ok"])
        self.assertEqual(result["unexpected_calls_at"], [])
        self.assertEqual([e["state"] for e in result["text"]["events"]], ["lost", "restored"])

    def test_empty_expectation_and_bad_initial_action(self):
        self.d["expected"] = []
        for f in self.frames[1:]:
            f["calls"] = []
        self.assertEqual(audit(self.d, 2)["unexpected_calls_at"], [0])
        self.frames[0]["calls"] = []
        self.assertTrue(audit(self.d, 2)["ok"])

    def test_order_and_duplicate(self):
        a = self.d["expected"][0]
        b = {"name": "check", "arguments": {}}
        self.d["expected"] = [a, b]
        for f, calls in zip(self.frames, [[a,b],[b,a],[a,b,b]]):
            f["calls"] = calls
        self.assertEqual(audit(self.d, 2)["unexpected_calls_at"], [1, 2])

    def test_nested_types_and_key_order(self):
        for obj in [self.d["expected"], *(f["calls"] for f in self.frames)]:
            obj[0]["arguments"] = {"visible": False, "items": [1, 2]}
        self.frames[0]["calls"][0]["arguments"] = {"items": [1, 2], "visible": False}
        self.frames[1]["calls"][0]["arguments"]["visible"] = 0
        self.frames[2]["calls"][0]["arguments"]["items"].reverse()
        self.assertEqual(audit(self.d, 2)["unexpected_calls_at"], [1, 2])

    def test_malformed_late_frame_beats_earlier_loss(self):
        for calls in [None, [None], [{"name":"x"}], [{"name":"x","arguments":"{}"}],
                      [{"name":"x","arguments":{"x":v}} for v in [float("nan")]],
                      [{"name":"x","arguments":{"x":"\ud800"}}]]:
            self.frames[-1]["calls"] = calls
            with self.assertRaises(ValueError):
                audit(self.d, 2)

    def test_misnumbered_or_missing(self):
        with self.assertRaises(ValueError):
            audit(self.d, 3)
        for i in [True, 0, 2, "1"]:
            self.frames[1]["step"] = i
            with self.assertRaises(ValueError):
                audit(self.d, 2)

    def test_cli_redacts_values_and_rejects_duplicate_keys(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "probe.json"
            for raw, code in [(sample.read_text(encoding="utf-8"), 1),
                              ('{"expected":[],"expected":[], "frames":[]}', 2)]:
                path.write_text(raw, encoding="utf-8")
                out, err = io.StringIO(), io.StringIO()
                with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                    self.assertEqual(main(["2", str(path)]), code)
                self.assertNotIn("locale", out.getvalue()+err.getvalue())
                if code == 2:
                    self.assertFalse(out.getvalue())

    def test_cli_decimal_precision(self):
        for left, right in [("1.0", "1.0000000000000001"), ("0.0", "1e-400"),
                            ("9007199254740992.0", "9007199254740993.0")]:
            self.numeric_case(left, right, 1)

    def test_cli_equivalent_decimal_values(self):
        self.numeric_case("1.00", "1e0", 0)
        self.numeric_case("1e400", "1.0e400", 0)

    def test_decimal_type_and_invalid_exponent(self):
        self.numeric_case("1", "1.0", 1)
        self.numeric_case("-0.0", "0.0", 1)
        self.numeric_case("1.0", "1e999999999999999999999999", 2)

    def numeric_case(self, left, right, expected):
        for call in [self.d["expected"], *(f["calls"] for f in self.frames)]:
            call[0]["arguments"] = {"value": ["LEFT"]}
        self.frames[1]["calls"][0]["arguments"] = {"value": ["RIGHT"]}
        raw = json.dumps(self.d).replace('"LEFT"', left).replace('"RIGHT"', right)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "trace.json"
            path.write_text(raw, encoding="utf-8")
            out, err = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                self.assertEqual(main(["2", str(path)]), expected)
            if expected == 2:
                self.assertFalse(out.getvalue())
            else:
                self.assertEqual(json.loads(out.getvalue())["unexpected_calls_at"],
                                 [1] if expected else [])
