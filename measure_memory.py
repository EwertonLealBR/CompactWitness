"""Compare traced Python allocations, not process RSS. Synthetic inputs only."""
import json
import tracemalloc

from carrycheck import check_lines, check


def stream(count):
    yield b'{"rules":["x"]}\n'
    for i in range(count):
        yield json.dumps(["x" + "a" * 4096 + str(i)]).encode() + b"\n"


def measure(count, incremental):
    tracemalloc.start()
    try:
        rows = stream(count)
        if incremental:
            result = check_lines(rows)
        else:
            result = check({**json.loads(next(rows)), "snapshots": [json.loads(row) for row in rows]})
        return result, tracemalloc.get_traced_memory()[1]
    finally:
        tracemalloc.stop()


if __name__ == "__main__":
    for size in (100, 5000):
        streamed, peak = measure(size, True)
        batch, other = measure(size, False)
        if streamed != batch or not batch["ok"] or batch["steps"] != size - 1:
            raise RuntimeError("Unexpected output")
        print(f"{size} snapshots: JSONL {peak} bytes, materialized list {other} bytes")
