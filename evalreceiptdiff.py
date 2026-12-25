"""Reconcile declared aggregates with complete raw seed-level measurements."""

from collections import defaultdict
from decimal import ROUND_HALF_UP, Decimal, localcontext

KEYS = ("method", "dataset", "split", "metric")


def key(r):
    k = tuple(r[x] for x in KEYS)
    if not all(isinstance(x, str) and x for x in k):
        raise ValueError("group identifiers must be nonempty strings")
    return k


def dec(x):
    if type(x) not in (int, float, str):
        raise ValueError("invalid numeric value")
    try:
        v = Decimal(str(x))
    except Exception as e:
        raise ValueError("bad decimal") from e
    if not v.is_finite() or v.adjusted() > 100 or v.adjusted() < -100:
        raise ValueError("numeric range unsupported")
    return v


def _unique_object(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError(f"duplicate JSON key: {key}")
        obj[key] = value
    return obj


def _finite_number(token):
    import math

    value = float(token)
    if not math.isfinite(value):
        raise ValueError("nonfinite JSON number")
    return value


def _read_json(text):
    import json

    return json.loads(
        text,
        object_pairs_hook=_unique_object,
        parse_constant=_finite_number,
        parse_float=_finite_number,
    )


def audit(b):
    if not isinstance(b, dict):
        raise ValueError("JSON object required")
    if not all(isinstance(b.get(k), list) for k in ("rows", "claims")) or not isinstance(
        b.get("comparisons", []), list
    ):
        raise ValueError("rows, claims and optional comparisons must be lists")
    raw = defaultdict(dict)
    claims = b["claims"]
    for r in b["rows"]:
        k = key(r)
        s = r["seed"]
        if type(s) is not int or s in raw[k]:
            raise ValueError("duplicate or invalid seed")
        raw[k][s] = dec(r["value"])
    if not claims:
        raise ValueError("no claims")
    seen = set()
    out = []
    with localcontext() as ctx:
        ctx.prec = 256
        for c in claims:
            k = key(c)
            if k in seen:
                raise ValueError("duplicate claim")
            seen.add(k)
            seeds = c["seeds"]
            digits = c["decimals"]
            if (
                not isinstance(seeds, list)
                or len(seeds) < 2
                or any(type(s) is not int for s in seeds)
                or len(set(seeds)) != len(seeds)
            ):
                raise ValueError("unique >=2 seed IDs required")
            if (
                type(digits) is not int
                or not 0 <= digits <= 10
                or c["unit"] not in ("native", "percent")
            ):
                raise ValueError("invalid rounding or unit")
            declared = {name: dec(c[name]) for name in ("mean", "sd")}
            missing = sorted(set(seeds) - raw[k].keys())
            extra = sorted(raw[k].keys() - set(seeds))
            r = {
                "group": dict(zip(KEYS, k)),
                "missing": missing,
                "extra": extra,
                "issues": [],
            }
            if missing or extra:
                r["issues"].append("seed_set_mismatch")
            if not missing:
                vals = [raw[k][s] * (100 if c["unit"] == "percent" else 1) for s in seeds]
                mean = sum(vals) / len(vals)
                sd = (sum((v - mean) ** 2 for v in vals) / (len(vals) - 1)).sqrt()
                q = Decimal(1).scaleb(-digits)
                for name, value in [("mean", mean), ("sd", sd)]:
                    rounded = value.quantize(q, rounding=ROUND_HALF_UP)
                    r[name + "_computed"] = str(rounded)
                    if declared[name] != rounded:
                        r["issues"].append(name + "_mismatch")
            out.append(r)
    comparisons = []
    with localcontext() as ctx:
        ctx.prec = 256
        for c in b.get("comparisons", []):
            left = key({**c, "method": c["left"]})
            right = key({**c, "method": c["right"]})
            seeds = c["seeds"]
            direction = c.get("direction", "higher")
            if (
                left == right
                or direction not in ("higher", "lower")
                or not isinstance(seeds, list)
                or len(seeds) < 2
                or any(type(s) is not int for s in seeds)
                or len(seeds) != len(set(seeds))
            ):
                raise ValueError("invalid paired comparison")
            expected = set(seeds)
            missing_left = sorted(expected - raw[left].keys())
            missing_right = sorted(expected - raw[right].keys())
            extra_left = sorted(raw[left].keys() - expected)
            extra_right = sorted(raw[right].keys() - expected)
            row = {
                "left": c["left"],
                "right": c["right"],
                "missing_left": missing_left,
                "missing_right": missing_right,
                "extra_left": extra_left,
                "extra_right": extra_right,
                "issues": [],
            }
            if missing_left or missing_right or extra_left or extra_right:
                row["issues"].append("paired_seed_set_mismatch")
            else:
                ds = [raw[left][s] - raw[right][s] for s in seeds]
                mean = sum(ds) / len(ds)
                sd = (sum((v - mean) ** 2 for v in ds) / (len(ds) - 1)).sqrt()
                orient = 1 if direction == "higher" else -1
                row.update(
                    mean_left_minus_right=str(mean),
                    sample_sd_of_deltas=str(sd),
                    wins=sum(v * orient > 0 for v in ds),
                    ties=sum(v == 0 for v in ds),
                    losses=sum(v * orient < 0 for v in ds),
                    seed_count=len(ds),
                )
            comparisons.append(row)
    unclaimed = [dict(zip(KEYS, k)) for k in raw.keys() - seen]
    return {
        "pass": not unclaimed and all(not r["issues"] for r in out + comparisons),
        "comparisons": comparisons,
        "results": out,
        "unclaimed_groups": sorted(unclaimed, key=str),
    }


__version__ = "0.2.1"


def main(argv=None):
    import argparse
    import json
    import sys
    from pathlib import Path

    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--version", action="version", version=f"evalreceiptdiff {__version__}")
    output = p.add_mutually_exclusive_group()
    output.add_argument("--summary", action="store_true", help="Print a one-line verdict")
    output.add_argument("--json", action="store_true", help="Print the full JSON report (default)")
    p.add_argument("bundle", type=Path)
    a = p.parse_args(argv)
    try:
        if a.bundle.stat().st_size > 16_000_000:
            raise ValueError("input exceeds 16 MB")
        b = _read_json(a.bundle.read_text(encoding="utf-8"))
        r = audit(b)
        if a.summary:
            verdict = "PASS" if r["pass"] else "REVIEW"
            print(
                f"{verdict}  claims={len(r['results'])}  extra_seeds={sum(len(row['extra']) for row in r['results'])}  unclaimed={len(r['unclaimed_groups'])}"
            )
        else:
            print(json.dumps(r, indent=2, ensure_ascii=True, allow_nan=False))
        return 0 if r["pass"] else 1
    except (
        ValueError,
        KeyError,
        TypeError,
        OSError,
        ImportError,
        OverflowError,
        AttributeError,
        IndexError,
        ArithmeticError,
        RecursionError,
    ) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
