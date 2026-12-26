"""Check both quick starts against one independently specified trace."""
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
PYTHON = [sys.executable, "-B"]
LOSS = {
    "ok": False, "steps": 3, "rules": 2,
    "events": [
        {"step": 1, "rule": 2, "state": "lost"},
        {"step": 2, "rule": 1, "state": "lost"},
        {"step": 3, "rule": 1, "state": "restored"},
        {"step": 3, "rule": 2, "state": "restored"},
    ],
}


def run(command, status):
    result = subprocess.run(command, cwd=ROOT, capture_output=True, timeout=20)
    if result.returncode != status or result.stderr:
        raise RuntimeError(f"{command[1:]} expected {status}, got {result.returncode}. "
                           "Run the example directly to inspect diagnostics.")
    return json.loads(result.stdout)


def same(actual, expected):
    # Python considers True == 1. The serialized contract must distinguish them.
    return json.dumps(actual, sort_keys=True) == json.dumps(expected, sort_keys=True)


def main():
    for command, steps, rules in [
        (PYTHON + ["carrycheck.py", "retained.json"], 1, 1),
        (["node", "node/check.mjs"], 3, 2),
    ]:
        if not same(run(command, 0), dict(ok=True, steps=steps, rules=rules, events=[])):
            raise RuntimeError("Unexpected passing control")
    for command in [PYTHON + ["carrycheck.py", "shared.json"], ["node", "node/shared.mjs"]]:
        if not same(run(command, 1), LOSS):
            raise RuntimeError(f"Unexpected loss or recovery in {command[1:]}")
    for args, status, changes in [([], 1, [1]), (["--fixed"], 0, [])]:
        result = run(PYTHON + ["probe_example.py", *args], status)
        expected = dict(ok=not changes, unexpected_calls_at=changes,
                          text=dict(ok=True, steps=2, rules=1, events=[]))
        if not same(result, expected):
            raise RuntimeError("Unexpected preview result")
    print("Six quick-start commands verified, including expected failures.")


if __name__ == "__main__":
    main()
