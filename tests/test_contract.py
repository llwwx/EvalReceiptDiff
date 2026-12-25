"""Exercise the checkout as users do and compare both controls with their reports."""

import io
import json
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr
from pathlib import Path

from evalreceiptdiff import audit, main

ROOT = Path(__file__).resolve().parents[1]


def load(name):
    return json.loads((ROOT / "examples" / (name + ".json")).read_text(encoding="utf8"))


def run_cli(*args):
    return subprocess.run(
        [sys.executable, *args],
        cwd=ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=90,
    )


class TestContract(unittest.TestCase):
    def test_direct_and_module_version(self):
        for command in (["evalreceiptdiff.py"], ["-m", "evalreceiptdiff"]):
            p = run_cli(*command, "--version")
            self.assertEqual((p.returncode, p.stdout.strip()), (0, "evalreceiptdiff 0.2.1"))

    def test_cli_and_saved_reports(self):
        cases = [
            (
                ["examples/safe.json"],
                "safe-report",
                0,
                "PASS  claims=1  extra_seeds=0  unclaimed=0",
            ),
            (
                ["examples/broken.json"],
                "broken-report",
                1,
                "REVIEW  claims=1  extra_seeds=1  unclaimed=0",
            ),
        ]
        for arguments, report_name, code, summary in cases:
            with self.subTest(arguments=arguments):
                obj = run_cli("-m", "evalreceiptdiff", *arguments, "--json")
                self.assertEqual(obj.returncode, code, obj.stderr)
                got, expected = json.loads(obj.stdout), load(report_name)

                self.assertEqual(got, expected)
                report = run_cli("evalreceiptdiff.py", *arguments, "--summary")
                self.assertEqual(report.returncode, code, report.stderr)
                self.assertEqual(report.stdout.strip(), summary)
                for suffix in ("", ".zh-CN"):
                    self.assertIn(
                        summary, (ROOT / f"assets/demo{suffix}.svg").read_text(encoding="utf8")
                    )

    def test_ambiguous_output_mode(self):
        p = run_cli("-m", "evalreceiptdiff", *["examples/safe.json"], "--summary", "--json")
        self.assertEqual(p.returncode, 2)
        self.assertIn("--summary", p.stderr)

    def test_invalid_input_never_looks_like_a_finding(self):
        valid = (ROOT / "examples" / "safe.json").read_text(encoding="utf8").lstrip()
        extra = [
            '"x":1,"x":2',
            '"x":NaN',
            '"x":Infinity',
            '"x":-Infinity',
            '"x":1e999',
            '"x":{"k":1,"k":2}',
        ]
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "bad.json"
            for payload in (
                "{",
                "{}",
                "null",
                "[]",
                "true",
                *("{" + s + "," + valid[1:] for s in extra),
            ):
                with self.subTest(payload=payload[:30]), redirect_stderr(io.StringIO()) as err:
                    path.write_text(payload, encoding="utf8")
                    self.assertEqual(main([str(path)]), 2)
                    self.assertIn("error:", err.getvalue())
            with path.open("wb") as f:
                f.truncate(16_000_001)
            with redirect_stderr(io.StringIO()) as err:
                self.assertEqual(main([str(path)]), 2)
            self.assertIn("16 MB", err.getvalue())
            self.assertEqual(
                run_cli("-m", "evalreceiptdiff", str(path.with_name("absent.json"))).returncode, 2
            )

    def test_determinism_and_input_ownership(self):
        for name in ("safe", "broken"):
            b = load(name)
            first = audit(b)
            self.assertEqual(b, load(name))
            self.assertEqual(audit(b), first)
            self.assertEqual(first, load(name + "-report"))


class TestClaimAccounting(unittest.TestCase):
    def test_half_up_and_permutation(self):
        b = load("safe")
        b["rows"] = b["rows"][:2]
        for row in b["rows"]:
            row["value"] = "1.005"
        b["claims"][0].update(seeds=[2, 1], mean="1.01", sd="0", unit="native")
        expected = audit(b)
        self.assertTrue(expected["pass"])
        b["rows"].reverse()
        self.assertEqual(audit(b), expected)
        b["rows"].append(dict(b["rows"][0], method="B"))
        self.assertEqual(audit(b)["unclaimed_groups"][0]["method"], "B")

    def test_missing_seed_is_not_a_partial_average(self):
        b = load("safe")
        b["rows"].pop()
        group = audit(b)["results"][0]
        self.assertNotIn("mean_computed", group)
        self.assertNotIn("sd_computed", group)

    def test_reject_invalid_receipts(self):
        for field, bad in (
            ("seeds", [1]),
            ("seeds", [1, True]),
            ("seeds", [2, 2]),
            ("unit", "%"),
            ("decimals", True),
            ("decimals", 11),
            ("method", ""),
            ("mean", "1e101"),
            ("sd", "oops"),
            ("mean", False),
        ):
            b = load("safe")
            b["claims"][0][field] = bad
            with self.subTest(field=field, bad=bad), self.assertRaises(ValueError):
                audit(b)
        b = load("safe")
        for claims in ([], b["claims"] * 2, {}):
            with self.assertRaises(ValueError):
                audit(dict(b, claims=claims))

    def test_pairs_require_different_methods_and_unique_seeds(self):
        b = load("safe")
        pair = dict(
            dataset="D", metric="accuracy", split="test", left="A", right="B", seeds=[1, 2, 3]
        )
        for patch in ({"left": "B"}, {"direction": "higher?"}, {"seeds": [1, 1]}):
            with self.subTest(patch=patch), self.assertRaises(ValueError):
                audit(dict(b, comparisons=[{**pair, **patch}]))

    def test_layered_interfaces(self):
        import io
        from contextlib import redirect_stdout

        from evalreceiptdiff import main

        args = ["examples/safe.json"]
        with redirect_stdout(io.StringIO()) as stream:
            self.assertEqual(main(args), 0)
        self.assertTrue(json.loads(stream.getvalue())["pass"])
        with redirect_stdout(io.StringIO()) as stream:
            self.assertEqual(main([*args, "--summary"]), 0)
        self.assertTrue(stream.getvalue().startswith("PASS  "))

    def test_json_fraction_is_finite(self):
        from evalreceiptdiff import _read_json

        self.assertEqual(_read_json('{"value": 1.25}')["value"], 1.25)
