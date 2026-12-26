import io
import json
import subprocess
import sys
import unittest
from pathlib import Path
from carrycheck import check_lines

MARK = "synthetic-private"
def payload(ids):
    return ("\n".join(json.dumps(x) for x in [{"rules":[MARK]}]+[
        {"step":i,"messages":[] if i==1 else [MARK]} for i in ids])+"\n").encode()

class Indexed(unittest.TestCase):
    def test_transitions(self):
        result=check_lines(io.BytesIO(payload([0,1,2])), indexed=True, expected_steps=2)
        self.assertEqual(result["events"],[{"step":1,"rule":1,"state":"lost"},
                                           {"step":2,"rule":1,"state":"restored"}])
    def test_invalid(self):
        for ids in ([0,0,2],[0,2,1],[1,2,3],[False,1,2],[0,1.0,2],[0,"1",2],[0,-1,2],[0,1]):
            with self.subTest(ids=ids), self.assertRaises(ValueError):
                check_lines(io.BytesIO(payload(ids)),indexed=True,expected_steps=2)
    def test_mixed(self):
        for line in [b'[]',b'{"step":1,"messages":[],"x":3}',b'{"step":1,"step":1,"messages":[]}',b'{"messages":[]}']:
            with self.assertRaises(ValueError):
                check_lines(io.BytesIO(payload([0])+line),indexed=True)
        with self.assertRaises(ValueError):
            check_lines(io.BytesIO(payload([0,1])))
    def test_cli(self):
        cmd=[sys.executable,"-I","-B",str(Path(__file__).with_name("carrycheck.py"))]
        for ids,expected in [([0,1,2],1),([0,0,2],2),([0,1],2),([0,2,1],2),([0,1,2,3],2)]:
            p=subprocess.run(cmd+["--indexed","--jsonl","--expect-steps","2","-"],
                             input=payload(ids),capture_output=True,timeout=10)
            self.assertEqual(p.returncode,expected)
            self.assertNotIn(MARK.encode(),p.stdout+p.stderr)
            if expected==2:self.assertFalse(p.stdout)
        for flags in (["--indexed"],["--jsonl","--indexed","--indexed"]):
            p=subprocess.run(cmd+flags+["-"],input=payload([0,1]),capture_output=True,timeout=10)
            self.assertEqual(p.returncode,2)
    def test_equal_content(self):
        fixture = Path(__file__).with_name("indexed.jsonl")
        p = subprocess.run([sys.executable, "-I", "-B", str(fixture.with_name("carrycheck.py")),
                            "--jsonl", "--indexed", "--expect-steps", "2", str(fixture)],
                           capture_output=True, timeout=10)
        self.assertEqual(p.returncode, 0)
        self.assertEqual(json.loads(p.stdout), {"ok": True, "rules": 1, "steps": 2, "events": []})
