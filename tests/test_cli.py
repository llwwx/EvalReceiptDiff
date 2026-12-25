import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class CLITest(unittest.TestCase):
    def run_cmd(self, args):
        return subprocess.run(
            [sys.executable, "evalreceiptdiff.py", *args],
            cwd=ROOT,
            text=True,
            capture_output=True,
        )

    def test_positive(self):
        r = self.run_cmd(["examples/safe.json"])
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue(json.loads(r.stdout)["pass"])

    def test_negative(self):
        r = self.run_cmd(["examples/broken.json"])
        self.assertEqual(r.returncode, 1, r.stderr)
        self.assertFalse(json.loads(r.stdout)["pass"])

    def test_invalid_input(self):
        r = self.run_cmd(["examples/absent.json"])
        self.assertEqual(r.returncode, 2, r.stderr)
