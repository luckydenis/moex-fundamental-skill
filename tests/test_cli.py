"""End-to-end CLI tests running offline against the fixture snapshots."""

import json
import os
import subprocess
import sys
import unittest

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIXTURES_DIR = os.path.join(REPO_ROOT, "tests", "fixtures")


def run_cli(*args: str) -> subprocess.CompletedProcess:
    env = dict(os.environ)
    env["MOEX_OFFLINE_DIR"] = FIXTURES_DIR
    return subprocess.run(
        [sys.executable, "-m", "moex_fundamentals", *args],
        cwd=REPO_ROOT,
        env=env,
        capture_output=True,
        text=True,
        timeout=120,
    )


class TestCli(unittest.TestCase):
    def test_help(self):
        result = run_cli("--help")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("screen", result.stdout)

    def test_screen_json(self):
        result = run_cli("screen", "--min-div-yield", "10", "--top", "5", "--format", "json")
        self.assertEqual(result.returncode, 0, result.stderr)
        rows = json.loads(result.stdout)
        self.assertLessEqual(len(rows), 5)
        self.assertTrue(rows)
        self.assertTrue(all(r["div_yield"] >= 10 for r in rows))

    def test_screen_csv(self):
        result = run_cli("screen", "--max-pe", "5", "--top", "10", "--format", "csv")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("ticker", result.stdout)

    def test_analyze(self):
        result = run_cli(
            "analyze", "SBER", "--format", "json",
            "--from", "2022-01-01", "--till", "2023-12-31",
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        record = json.loads(result.stdout)
        self.assertEqual(record["ticker"], "SBER")
        self.assertIn("pe", record)

    def test_history(self):
        result = run_cli(
            "history", "SBER",
            "--from", "2022-01-01", "--till", "2023-12-31", "--format", "json",
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        payload = json.loads(result.stdout)
        self.assertEqual(payload["ticker"], "SBER")
        self.assertGreater(payload["candles"], 480)

    def test_list(self):
        result = run_cli("list", "--top", "3", "--format", "json")
        self.assertEqual(result.returncode, 0, result.stderr)
        rows = json.loads(result.stdout)
        self.assertEqual(len(rows), 3)

    def test_unknown_ticker_exits_nonzero(self):
        result = run_cli("analyze", "ZZZZNOTEXIST", "--format", "json")
        self.assertNotEqual(result.returncode, 0)


if __name__ == "__main__":
    unittest.main()
