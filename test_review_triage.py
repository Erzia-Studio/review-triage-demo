import json
from pathlib import Path
import subprocess
import sys
import unittest

HERE = Path(__file__).resolve().parent
FIXTURE = (HERE / "sample.csv").read_text(encoding="utf-8")
HEADER = FIXTURE.splitlines()[0]


def run_csv(content):
    return subprocess.run(
        [sys.executable, str(HERE / "review_triage.py"), "-"],
        input=content, capture_output=True, text=True,
    )


class CliTest(unittest.TestCase):
    def test_file(self):
        completed = subprocess.run(
            [sys.executable, str(HERE / "review_triage.py"), str(HERE / "sample.csv")],
            capture_output=True, text=True, check=True,
        )
        self.assertEqual(json.loads(completed.stdout), {
            "unique_reviews": 6, "low_rating_reviews": 4,
            "issue_counts": [
                {"app_id": "demo.notes", "version": "1.1", "issue": "sync", "count": 1},
                {"app_id": "demo.reader", "version": "2.2", "issue": "login", "count": 2},
                {"app_id": "demo.reader", "version": None, "issue": "crash", "count": 1},
            ],
        })

    def test_order_and_exact_duplicate(self):
        lines = FIXTURE.splitlines()
        reordered = "\n".join([lines[0], *reversed(lines[1:]), lines[1]]) + "\n"
        self.assertEqual(run_csv(FIXTURE).stdout, run_csv(reordered).stdout)

    def test_zero_valid(self):
        for content in (HEADER + "\n", HEADER + "\na,1,2026-12-19T14:00:00Z,3,v1,new,\n"):
            result = run_csv(content)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(json.loads(result.stdout)["low_rating_reviews"], 0)

    def test_failures_produce_no_json(self):
        for invalid in (
            "",
            HEADER + "\na,1,2026-12-19T14:00:00Z,0,1,new,crash\n",
            HEADER + "\na,1,2026-12-19T14:00:00,1,1,new,crash\n",
            HEADER + "\na,1,2026-12-19T14:00:00Z,1,1,new\n",
            HEADER + "\na,1,2026-12-19T14:00:00Z,1,1,other,crash\n",
        ):
            result = run_csv(invalid)
            self.assertEqual(result.returncode, 2, result.stdout)
            self.assertEqual(result.stdout, "")
            self.assertIn("error:", result.stderr)

    def test_conflicting_equal_times(self):
        result = run_csv(HEADER + "\na,r,2026-12-19T14:00:00Z,1,v1,new,crash\na,r,2026-12-19T15:00:00+01:00,2,v1,edited,login\n")
        self.assertEqual(result.returncode, 2)
        self.assertIn("conflicting duplicate", result.stderr)


if __name__ == "__main__":
    unittest.main()
