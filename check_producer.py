"""Check indexed JSONL and the exit status of a trusted local Python producer."""
import json
from pathlib import Path
import subprocess
import sys
from threading import Event, Timer

from carrycheck import check_lines


def capture(script, args, steps, *, timeout=60):
    """Run one trusted script. It must not delegate the output pipe to children."""
    path = Path(script).resolve(strict=True)
    if not path.is_file() or path.suffix != ".py" or type(steps) is not int or steps < 1:
        raise ValueError
    with subprocess.Popen(
        [sys.executable, "-B", "-X", "utf8", str(path), *args],
        stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
    ) as process:
        expired = Event()

        def expire():
            expired.set()
            if process.poll() is None:
                process.kill()

        deadline = Timer(timeout, expire)
        try:
            deadline.start()
            report = check_lines(process.stdout, indexed=True, expected_steps=steps)
            status = process.wait()
        finally:
            deadline.cancel()
            if deadline.ident is not None:
                deadline.join()
            if process.poll() is None:
                process.kill()
        if expired.is_set() or status:
            raise ValueError
        return report


def main(args):
    if args in (["--help"], ["-h"]):
        print("Usage: python check_producer.py STEPS TRUSTED_SCRIPT.py [ARG ...]")
        print("Runs local Python code. Supply indexed JSONL on stdout within 60 seconds.")
        return 0
    try:
        if len(args) < 2 or not args[0].isascii() or not args[0].isdigit():
            raise ValueError
        result = capture(args[1], args[2:], int(args[0]))
    except (OSError, ValueError, RecursionError, RuntimeError):
        print("Check failed. Verify the producer, timeout and indexed input.", file=sys.stderr)
        return 2
    print(json.dumps(result))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
