import io
import json
import subprocess
import sys
import unittest
from pathlib import Path

from carrycheck import check, check_lines, check_steps, StepMismatch


class StreamTests(unittest.TestCase):
    def test_boundary_cut_and_extra_rows(self):
        cmd = [sys.executable, "-B", str(Path(__file__).with_name("carrycheck.py"))]
        for count in range(5):
            payload = b'{"rules":["private"]}\n' + b'["private"]\n' * count
            result = subprocess.run(cmd + ["--expect-steps", "2", "--jsonl", "-"],
                                    input=payload, capture_output=True)
            self.assertEqual(result.returncode, 0 if count == 3 else 2)
            if count != 3:
                self.assertEqual(result.stdout, b"")
                self.assertIn(b"steps than expected", result.stderr)
            self.assertNotIn(b"private", result.stdout + result.stderr)

    def test_step_count_is_independent_of_rule_failures(self):
        data = {"rules": ["x"], "snapshots": [["x"], []]}
        self.assertFalse(check(data, expected_steps=1)["ok"])
        with self.assertRaises(StepMismatch):
            check(data, expected_steps=2)
        for invalid in [0, -1, True, 1.0, "1"]:
            with self.assertRaises(ValueError):
                check(data, expected_steps=invalid)

    def test_excess_stops_consumption(self):
        def rows():
            yield ["x"]
            yield ["x"]
            yield ["x"]
            self.fail("Consumed data beyond the first excess snapshot")
        with self.assertRaises(StepMismatch):
            check_steps(["x"], rows(), expected_steps=1)

    def test_last_snapshot_masks_loss(self):
        snapshots = [["a"], [], ["a"]]
        self.assertTrue(check_steps(["a"], snapshots[::2])["ok"])
        self.assertFalse(check_steps(["a"], iter(snapshots))["ok"])

    def test_one_pass(self):
        def steps():
            same_buffer = ["x"]
            yield same_buffer
            same_buffer.clear()
            yield same_buffer
            same_buffer.append("x")
            yield same_buffer
        self.assertEqual([x["state"] for x in check_steps(["x"], steps())["events"]],
                         ["lost", "restored"])

    def test_cli_parity(self):
        root = Path(__file__).parent
        for name in ["demo", "roles", "quoted"]:
            data = json.loads((root / (name + ".json")).read_text())
            rows = [{"rules": data["rules"]}, *data["snapshots"]]
            raw = "\r\n".join(map(json.dumps, rows)).encode("utf-8-sig")
            proc = subprocess.run([sys.executable, "-B", str(root / "carrycheck.py"),
                                   "--jsonl", "-"], input=raw, capture_output=True)
            self.assertEqual(proc.returncode, 1)
            self.assertEqual(json.loads(proc.stdout), check(data))

    def test_truncated_or_invalid(self):
        for raw in [b'', b'{}', b'{"rules":["a"]}\n["a"]',
                    b'{"rules":["a"]}\n["a"]\n[]\n["private',
                    b'{"rules":["a"]}\n["a"]\n\n[]']:
            with self.assertRaises(ValueError):
                check_lines(io.BytesIO(raw))
