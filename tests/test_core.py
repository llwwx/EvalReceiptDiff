import json
import unittest
from pathlib import Path

from evalreceiptdiff import audit


def f(n="safe"):
    return json.loads(Path("examples/" + n + ".json").read_text(encoding="utf-8"))


class Test(unittest.TestCase):
    def test_safe(self):
        self.assertTrue(audit(f())["pass"])

    def test_extra_seed(self):
        self.assertEqual(audit(f("broken"))["results"][0]["extra"], [1])

    def test_sd(self):
        b = f()
        b["claims"][0]["sd"] = "1.63"
        self.assertIn("sd_mismatch", audit(b)["results"][0]["issues"])

    def test_unit(self):
        b = f()
        b["claims"][0]["unit"] = "native"
        self.assertFalse(audit(b)["pass"])

    def test_missing(self):
        b = f()
        b["rows"].pop()
        self.assertEqual(audit(b)["results"][0]["missing"], [3])

    def test_duplicate(self):
        b = f()
        b["rows"].append(b["rows"][0])
        with self.assertRaises(ValueError):
            audit(b)
