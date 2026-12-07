import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


class ReportTests(unittest.TestCase):
    def report(self, rows):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "feed.jsonl"
            path.write_text("".join(json.dumps(row) + "\n" for row in rows))
            return subprocess.run([sys.executable, "-B", "report.py", str(path)], capture_output=True, text=True)

    def test_unicode_and_zero_and_duplicate_counts(self):
        run = self.report([dict(label="ＦＯＯ/Bar", count=0), dict(label="Foo bar", count=3),
                           dict(label="Straße", count=2), dict(label="STRASSE", count=-2),
                           dict(label="   ", count=2), dict(label="   ", count=-1)])
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertEqual(json.loads(run.stdout), {"rows": 6, "totals": {"foo bar": 3, "strasse": 0, "": 1}})

    def test_rejects_invalid_type(self):
        run = self.report([dict(label="correct", count=True)])
        self.assertEqual((run.returncode, run.stdout), (2, ""))
        self.assertIn("invalid parcel fields", run.stderr)

    def test_empty_has_no_fake_rows(self):
        run = self.report([])
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertEqual(json.loads(run.stdout), {"rows": 0, "totals": {}})

    def test_high_cardinality(self):
        rows = [dict(label=f"Box-{i}", count=i) for i in range(200)]
        run = self.report(rows)
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertEqual(json.loads(run.stdout), {"rows": 200, "totals": {f"box {i}": i for i in range(200)}})
