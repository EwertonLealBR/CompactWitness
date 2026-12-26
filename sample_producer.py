"""Synthetic producer. Use --fail to simulate an error after the final row."""
from pathlib import Path
import sys

if sys.argv[1:] not in ([], ["--fail"]):
    raise SystemExit(2)
sys.stdout.buffer.write(Path(__file__).with_name("indexed.jsonl").read_bytes())
sys.stdout.buffer.flush()
if sys.argv[1:]:
    raise SystemExit(17)
