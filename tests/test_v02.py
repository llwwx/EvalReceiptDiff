import unittest
from evalreceiptdiff import audit


def f(direction="higher"):
    k = {"dataset": "D", "split": "test", "metric": "score"}
    rows = []
    for m, vals in [("A", [1, 2]), ("B", [1, 1])]:
        for s, v in enumerate(vals):
            rows.append({**k, "method": m, "seed": s, "value": v})
    claims = [
        {
            **k,
            "method": "A",
            "seeds": [0, 1],
            "mean": "1.5",
            "sd": "0.7",
            "unit": "native",
            "decimals": 1,
        },
        {
            **k,
            "method": "B",
            "seeds": [0, 1],
            "mean": "1.0",
            "sd": "0.0",
            "unit": "native",
            "decimals": 1,
        },
    ]
    return {
        "rows": rows,
        "claims": claims,
        "comparisons": [
            {**k, "left": "A", "right": "B", "seeds": [0, 1], "direction": direction}
        ],
    }


class V02(unittest.TestCase):
    def test_pair(self):
        r = audit(f())
        self.assertTrue(r["pass"])
        x = r["comparisons"][0]
        self.assertEqual((x["wins"], x["ties"], x["losses"]), (1, 1, 0))
        self.assertEqual(x["mean_left_minus_right"], "0.5")

    def test_lower(self):
        self.assertEqual(audit(f("lower"))["comparisons"][0]["losses"], 1)

    def test_missing(self):
        b = f()
        b["rows"].pop()
        self.assertIn("paired_seed_set_mismatch", audit(b)["comparisons"][0]["issues"])
