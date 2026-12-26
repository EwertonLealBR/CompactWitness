"""Compare a fixed synthetic probe across reductions. Never execute its calls."""
import json
from decimal import Decimal, InvalidOperation
import sys
from pathlib import Path

from carrycheck import check_steps, unique, valid_text


def typed(value):
    """Compare JSON by type and value, without rounding decimal tokens."""
    if value is None or type(value) in (int, bool):
        return type(value), value
    if isinstance(value, str):
        value.encode("utf-8")
        return str, value
    if type(value) is float:
        # A caller passing parsed floats may already have lost precision.
        value = Decimal(str(value))
    if isinstance(value, Decimal) and value.is_finite():
        return Decimal, value.is_signed(), value
    if isinstance(value, list):
        return list, tuple(typed(item) for item in value)
    if isinstance(value, dict):
        if not all(isinstance(key, str) for key in value):
            raise ValueError
        return dict, tuple((typed(k), typed(value[k])) for k in sorted(value))
    raise ValueError


def signature(calls):
    if not isinstance(calls, list):
        raise ValueError
    for call in calls:
        if not isinstance(call, dict) or set(call) != {"name", "arguments"}:
            raise ValueError
        if not valid_text(call["name"]) or not isinstance(call["arguments"], dict):
            raise ValueError
    return typed(calls)


def audit(data, steps):
    if type(steps) is not int or steps < 1:
        raise ValueError
    if not isinstance(data, dict) or set(data) != {"rules", "expected", "frames"}:
        raise ValueError
    want = signature(data["expected"])
    frames = data["frames"]
    if not isinstance(frames, list) or len(frames) != steps + 1:
        raise ValueError
    snapshots, mismatches = [], []
    for i, frame in enumerate(frames):
        if not isinstance(frame, dict) or set(frame) != {"step", "messages", "calls"}:
            raise ValueError
        if type(frame["step"]) is not int or frame["step"] != i:
            raise ValueError
        snapshots.append(frame["messages"])
        if signature(frame["calls"]) != want:
            mismatches.append(i)
    text = check_steps(data["rules"], snapshots, expected_steps=steps)
    return {"ok": text["ok"] and not mismatches, "text": text,
            "unexpected_calls_at": mismatches}


def main(args):
    try:
        if len(args) != 2:
            raise ValueError
        data = json.loads(
            Path(args[1]).read_text(encoding="utf-8"),
            object_pairs_hook=unique,
            parse_float=Decimal,
        )
        result = audit(data, int(args[0]))
    except (ValueError, InvalidOperation, OSError, RecursionError):
        print("Expected: check_actions.py STEPS FILE with valid synthetic frames", file=sys.stderr)
        return 2
    print(json.dumps(result))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
