"""Check explicit text invariants across compaction snapshots, offline."""
import json
import sys
from pathlib import Path


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError
    return obj


def valid_text(value):
    if not isinstance(value, str) or not value.strip():
        return False
    # The JSON decoder accepts escaped lone surrogates. Node rejects them.
    try:
        value.encode("utf-8")
    except UnicodeEncodeError:
        return False
    return True


def parse_entry(value, field):
    if valid_text(value):
        return None, value
    if not isinstance(value, dict) or set(value) != {"role", field}:
        raise ValueError
    role, text = value["role"], value[field]
    if not valid_text(role) or role != role.strip() or not valid_text(text):
        raise ValueError
    return role, text


def parse_rule(rule):
    mode = "contains"
    if isinstance(rule, dict) and "match" in rule:
        rule = rule.copy()
        mode = rule.pop("match")
        if mode not in ("contains", "exact"):
            raise ValueError
    return (*parse_entry(rule, "marker"), mode)


def check(data, *, expected_steps=None):
    if not isinstance(data, dict) or set(data) != {"rules", "snapshots"}:
        raise ValueError
    rules, snapshots = data["rules"], data["snapshots"]
    if not isinstance(snapshots, list):
        raise ValueError
    return check_steps(rules, snapshots, expected_steps=expected_steps)


class StepMismatch(ValueError):
    """The run ended early or produced more snapshots than planned."""


def check_steps(rules, snapshots, *, expected_steps=None):
    """Consume an iterable once. Retain only rule state and transitions."""
    if expected_steps is not None and (type(expected_steps) is not int or expected_steps < 1):
        raise ValueError
    if not isinstance(rules, list) or not rules:
        raise ValueError
    rules = [parse_rule(rule) for rule in rules]
    if len(set(rules)) != len(rules):
        raise ValueError
    scoped = any(role is not None for role, _, _ in rules)
    present = [True] * len(rules)
    events = []
    step = -1
    for step, snapshot in enumerate(snapshots):
        if expected_steps is not None and step > expected_steps:
            raise StepMismatch("More steps than expected")
        if not isinstance(snapshot, list):
            raise ValueError
        messages = [parse_entry(msg, "content") for msg in snapshot]
        if scoped and any(role is None for role, _ in messages):
            raise ValueError
        for i, (role, marker, mode) in enumerate(rules):
            found = any((role is None or role == source)
                        and (marker == text if mode == "exact" else marker in text)
                        for source, text in messages)
            if step == 0 and not found:
                raise ValueError
            if present[i] != found:
                events.append({"step": step, "rule": i + 1,
                               "state": "restored" if found else "lost"})
            present[i] = found
    if expected_steps is not None and step != expected_steps:
        raise StepMismatch("Fewer steps than expected")
    if step < 1:
        raise ValueError
    return {"ok": not events, "steps": step, "rules": len(rules), "events": events}


def indexed_rows(rows):
    """Check producer positions before exposing the messages to the checker."""
    for position, row in enumerate(rows):
        if not isinstance(row, dict) or set(row) != {"step", "messages"}:
            raise ValueError
        if type(row["step"]) is not int or row["step"] != position:
            raise StepMismatch("Expected consecutive step numbers starting at zero")
        yield row["messages"]


def check_lines(stream, *, expected_steps=None, indexed=False):
    lines = iter(stream)
    header = json.loads(next(lines, b"").decode("utf-8-sig"), object_pairs_hook=unique)
    if not isinstance(header, dict) or set(header) != {"rules"}:
        raise ValueError
    rows = (json.loads(line.decode("utf-8"), object_pairs_hook=unique) for line in lines)
    if indexed:
        rows = indexed_rows(rows)
    return check_steps(header["rules"], rows, expected_steps=expected_steps)


def main(args):
    usage = f"Usage: python {Path(__file__).name} [--jsonl [--indexed]] [--expect-steps N] FILE (or - for stdin)"
    if args in (["--help"], ["-h"]):
        print(usage)
        print("Check literal markers after each compaction. Input is UTF-8 JSON.")
        print("--jsonl           Read a rules header, then one snapshot array per line.")
        print("--indexed         Require consecutive step numbers in JSONL rows.")
        print("--expect-steps N  Require N transitions after the baseline.")
        print("Exit: 0 retained, 1 lost at least once, 2 invalid or incomplete input.")
        return 0
    indexed = False
    streaming = False
    expected = None
    try:
        while args and args[0].startswith("--"):
            if args[0] == "--jsonl" and not streaming:
                streaming = True
                args = args[1:]
            elif args[0] == "--indexed" and not indexed:
                indexed = True
                args = args[1:]
            elif args[0] == "--expect-steps" and expected is None and len(args) >= 2:
                if not args[1].isascii() or not args[1].isdigit():
                    raise ValueError
                expected = int(args[1])
                if expected < 1:
                    raise ValueError
                args = args[2:]
            else:
                raise ValueError
        if len(args) != 1 or (indexed and not streaming):
            print(usage, file=sys.stderr)
            return 2
        if streaming:
            if args[0] == "-":
                result = check_lines(sys.stdin.buffer, expected_steps=expected, indexed=indexed)
            else:
                with Path(args[0]).open("rb") as stream:
                    result = check_lines(stream, expected_steps=expected, indexed=indexed)
        else:
            raw = sys.stdin.buffer.read() if args[0] == "-" else Path(args[0]).read_bytes()
            result = check(json.loads(raw.decode("utf-8-sig"), object_pairs_hook=unique),
                           expected_steps=expected)
    except StepMismatch as exc:
        print(str(exc), file=sys.stderr)
        return 2
    except (OSError, ValueError, RecursionError):
        print("Invalid input. Check format and baseline coverage.", file=sys.stderr)
        return 2
    print(json.dumps(result))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
