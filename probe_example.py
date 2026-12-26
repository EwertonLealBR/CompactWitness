"""Run a fixed, side-effect-free probe before and after each local reduction."""
from copy import deepcopy
import json
import sys

from check_actions import signature
from carrycheck import check_steps


def observe(history, budgets, reduce, probe, rules, expected):
    """Use trusted synchronous functions on plain synthetic data only."""
    if not isinstance(budgets, (list, tuple)) or not budgets:
        raise ValueError
    plan = deepcopy(tuple(budgets))
    if not callable(reduce) or not callable(probe):
        raise ValueError
    rows, rules, expected = deepcopy(history), deepcopy(rules), deepcopy(expected)
    want = signature(expected)
    mismatches = []

    def snapshots():
        current = rows
        for step in range(len(plan) + 1):
            if step:
                current = reduce(current, plan[step - 1])
            # check_steps validates and observes this snapshot before resuming.
            yield current
            if signature(probe(deepcopy(current))) != want:
                mismatches.append(step)

    text = check_steps(rules, snapshots(), expected_steps=len(plan))
    return {"ok": text["ok"] and not mismatches, "text": text,
            "unexpected_calls_at": mismatches}


def example(fixed):
    marker = "[[locale=pt-BR]]"
    rule = {"role": "system", "marker": marker, "match": "exact"}
    history = [{"role": "system", "content": marker},
               {"role": "user", "content": "Prepare a prévia."}]

    def compact(rows, limit):
        # A synthetic summary contradicts the system preference for one step.
        return rows[:1] + ([{"role": "assistant", "content": "Summary: use English."}]
                           if limit == 2 else [])

    def preview(rows):
        english = any(r["content"] == "Summary: use English." for r in rows)
        if fixed and any(r["role"] == "system" and r["content"] == marker for r in rows):
            english = False
        return [{"name": "preview", "arguments": {"locale": "en" if english else "pt-BR"}}]

    return observe(history, [2, 1], compact, preview, [rule],
                   [{"name": "preview", "arguments": {"locale": "pt-BR"}}])


if __name__ == "__main__":
    if sys.argv[1:] not in ([], ["--fixed"]):
        sys.exit(2)
    result = example(bool(sys.argv[1:]))
    print(json.dumps(result))
    sys.exit(0 if result["ok"] else 1)
