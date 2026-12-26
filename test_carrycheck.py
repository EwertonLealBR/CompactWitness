import json
from itertools import product
import subprocess
import sys
import unittest
from pathlib import Path
from carrycheck import check


class TestCarry(unittest.TestCase):
    def test_exact_and_contains_same_role(self):
        raw = Path(__file__).with_name("quoted.json").read_text()
        data = json.loads(raw)
        expected = [{"step": 1, "rule": 2, "state": "lost"},
                    {"step": 2, "rule": 2, "state": "restored"}]
        for text in ["Obsolete: Review only", "Review only!", "Review only\n"]:
            data["snapshots"][1][0]["content"] = text
            self.assertEqual(check(data)["events"], expected)
            self.assertEqual(data["rules"][1]["match"], "exact")
        result = self.run_cli(raw)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(json.loads(result.stdout)["events"], expected)

    def test_exact_rejects_bad_baseline_mode_and_duplicate(self):
        data = json.loads(Path(__file__).with_name("quoted.json").read_text())
        for mode in ["contains", "Exact", "", None, False, []]:
            data["rules"][1]["match"] = mode
            with self.assertRaises(ValueError):
                check(data)
        data["rules"][1]["match"] = "exact"
        data["snapshots"][0][0]["content"] = "Old: Review only"
        with self.assertRaises(ValueError):
            check(data)

    def test_all_five_step_role_transitions(self):
        roles = ["system", "user", "assistant"]
        states = [[]] + [[dict(role=r, content="a")] for r in roles]
        rules = ["a", dict(role="system", marker="a"), dict(role="user", marker="a")]
        for seq in product(range(4), repeat=5):
            expected = []
            before = (True, True, True)
            for step, x in enumerate(seq, 1):
                after = (bool(x), x == 1, x == 2)
                for rule, (old, new) in enumerate(zip(before, after), 1):
                    if old != new:
                        expected.append(dict(step=step, rule=rule,
                                             state="restored" if new else "lost"))
                before = after
            history = [states[1] + states[2]] + [states[x] for x in seq]
            result = check(dict(rules=rules, snapshots=history))
            self.assertEqual(result["events"], expected, seq)
            self.assertEqual(result["ok"], not expected, seq)

    def test_scoped_cli(self):
        source = Path(__file__).with_name("roles.json").read_text()
        result = self.run_cli(source)
        self.assertEqual(result.returncode, 1)
        self.assertNotIn(b"locale", result.stdout + result.stderr)
        self.assertEqual(json.loads(result.stdout)["events"], [
            {"step": 1, "rule": 2, "state": "lost"},
            {"step": 2, "rule": 2, "state": "restored"}])

    def test_scoped_input_requires_roles_and_baseline(self):
        data = json.loads(Path(__file__).with_name("roles.json").read_text())
        for message in ["x", {"role": "user", "content": "[[locale=pt-BR]]"},
                        {"role": " system", "content": "x"}, {"role": [], "content": "x"}]:
            data["snapshots"][0] = [message]
            self.assertEqual(self.run_cli(json.dumps(data)).returncode, 2)

    def test_distinct_roles_and_stable_event_order(self):
        roles = ["system", "user"]
        rules = [dict(role=r, marker="a") for r in roles]
        start = [dict(role=r, content="a") for r in roles]
        events = check(dict(rules=rules, snapshots=[start, [], start]))["events"]
        self.assertEqual([(e["step"], e["rule"]) for e in events],
                         [(1, 1), (1, 2), (2, 1), (2, 2)])

    def test_restore_does_not_hide_loss(self):
        data = json.loads(Path(__file__).with_name("demo.json").read_text())
        self.assertEqual(check(data)["events"], [
            {"step": 2, "rule": 2, "state": "lost"},
            {"step": 3, "rule": 2, "state": "restored"}])

    def test_no_join_across_messages(self):
        result = check({"rules": ["ab"], "snapshots": [["ab"], ["a", "b"], []]})
        self.assertEqual(len(result["events"]), 1)
        self.assertFalse(result["ok"])

    def test_invalid(self):
        for rules, snapshots in [([], [[], []]), (["x"], [["y"], ["x"]]),
                                 (["x"], [["x"]]), (["x", "x"], [["x"], []]),
                                 ([" "], [[" "], []]), (["x"], [["x"], "x"])]:
            with self.assertRaises(ValueError):
                check(dict(rules=rules, snapshots=snapshots))

    def test_cli(self):
        for end, code in [(["ç-private"], 0), ([], 1), (None, 2)]:
            raw = json.dumps(dict(rules=["ç-private"], snapshots=[["ç-private"], end]))
            p = self.run_cli(raw)
            self.assertEqual(p.returncode, code)
            self.assertNotIn(b"private", p.stdout + p.stderr)
            if code != 2:
                self.assertEqual(json.loads(p.stdout)["ok"], code == 0)

    def run_cli(self, raw):
        return subprocess.run([sys.executable, "-B", str(Path(__file__).with_name("carrycheck.py")), "-"],
                              input=raw.encode(), capture_output=True)

    def test_duplicate_keys(self):
        self.assertEqual(self.run_cli('{"rules":[],"rules":["x"],"snapshots":[["x"],["x"]]}').returncode, 2)
