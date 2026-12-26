"""Offline comparison. Put the toolturn-check checkout on PYTHONPATH."""
import json
from itertools import permutations

from toolturn import check as pairing
from carrycheck import check_steps


def conversation(order):
    return [
        {"role": "system", "content": "Review only"},
        {"role": "user", "content": "Compare the drafts"},
        {"role": "assistant", "tool_calls": [
            {"id": i, "type": "function", "function": {"name": "draft", "arguments": "{}"}}
            for i in sorted(order)]},
        *[{"role": "tool", "tool_call_id": i, "content": "Draft " + i} for i in order],
        {"role": "assistant", "content": "Review only"},
    ]


def verify(messages):
    report = pairing(messages, "openai")
    if report.findings:
        raise ValueError("Tool pairing failed")
    # Only project instruction text after checking the complete tool history.
    return [{"role": m["role"], "content": m["content"]} for m in messages
            if m["role"] in ("system", "assistant") and m.get("content")]


def run():
    rule = {"role": "system", "marker": "Review only", "match": "exact"}
    totals = dict(cases=0, instruction_lost=0, pinned_losses=0, invalid_controls=0)
    for width in range(1, 5):
        for order in permutations("abcd"[:width]):
            original = conversation(order)
            base = verify(original)
            for missing in range(width):
                damaged = original.copy()
                del damaged[3 + missing]
                if not pairing(damaged, "openai").findings:
                    raise AssertionError("Missing result went undetected")
                totals["invalid_controls"] += 1
            report = pairing(original, "openai")
            for minimum in range(len(original) + 1):
                tail = original[report.suffix(minimum):]
                pinned = tail if tail == original else original[:1] + tail
                result = check_steps([rule], [base, verify(tail), verify(pinned)], expected_steps=2)
                lost = minimum < len(original)
                expected = [{"step": 1, "rule": 1, "state": "lost"},
                            {"step": 2, "rule": 1, "state": "restored"}] if lost else []
                if result["events"] != expected:
                    raise AssertionError((order, minimum, result))
                totals["cases"] += 1
                totals["instruction_lost"] += int(not result["ok"])
                totals["pinned_losses"] += int(not check_steps([rule], [base, verify(pinned)])["ok"])
    return totals


if __name__ == "__main__":
    print(json.dumps(run()))
