<p align="center">
  <img src="assets/banner.svg" alt="EvalReceiptDiff · Evaluation  /  Seed receipts" width="960">
</p>

<h1 align="center">EvalReceiptDiff</h1>

<p align="center"><strong>Which runs actually contributed to the mean?</strong></p>

<p align="center"><img src="assets/badges.svg" alt="Python 3.10+ · Dependencies 0 · Version 0.2.1 · Ruff 0.17.8 · License 0BSD" width="632"></p>

<p align="center"><strong>English</strong> · <a href="README.zh-CN.md">简体中文</a> · <a href="examples/">Examples</a> · <a href="tests/">Tests</a></p>

[Quick start](#quick-start) · [Integration](#integration) · [Data contract](#data-contract) · [CLI reference](#cli-reference) · [Scope and limits](#scope-and-limits) · [Development and verification](#development-and-verification)

## Why EvalReceiptDiff?

The three accuracy values are `.80`, `.82` and `.84`. The broken claim reports `83.00 ± 1.41` percent. Those numbers match seeds 2 and 3 exactly, yet the original run for seed 1 is still in the receipt.

- A table silently drops the lowest-scoring run.
- Fractions are compared directly against percentages.
- A paired comparison includes different seeds on the two sides.

![Accuracy in percent · sample standard deviation](assets/concept.svg)

## Quick start

From the repository root, use Python 3.10+ · standard library only.

```bash
python -m pip install .
evalreceiptdiff examples/safe.json --summary
python -m evalreceiptdiff examples/safe.json --json
```

To exercise a deliberate failure directly from the checkout, run the next command. Exit `1` is expected. Omit `--summary` for the full JSON report.

```bash
python evalreceiptdiff.py examples/broken.json --summary
```

![Recorded CLI output and exit codes for EvalReceiptDiff](assets/demo.svg)

[Passing report](examples/safe-report.json) · [Failing report](examples/broken-report.json) · [Original plot](assets/demo.png). Both controls use synthetic data.

## Integration

Rows are grouped by `(method, dataset, split, metric)`. The checker reconciles seed sets, scales raw values by 100 for `percent`, computes the sample SD with denominator `n − 1` and rounds with `ROUND_HALF_UP`. Paired statistics require an exact seed match. Differences use left minus right in native units.

```python
import json
from pathlib import Path
from evalreceiptdiff import audit

bundle = json.loads(Path("examples/broken.json").read_text(encoding="utf-8"))
group = audit(bundle)["results"][0]
assert group["extra"] == [1]
assert group["mean_computed"] == "83.00"
```

After installing the project in CI, add this step. Replace the control with your own input when auditing a real run.

```yaml
- name: Check EvalReceiptDiff control
  run: python -m evalreceiptdiff examples/safe.json --summary
```

## Data contract

| Field | Contract |
|---|---|
| `rows` | Grouping keys are nonempty strings. Each group has one `value` per integer `seed`. Use decimal strings for exact input. |
| `claims` | One claim per group. Give at least two distinct `seeds`, `unit` (`native` or `percent`), `mean`, `sd` and `decimals` from 0 to 10. |
| `comparisons` | Optional `left` and `right` methods with dataset, split, metric, seeds and `direction` (`higher` or `lower`). |
| `results` | Missing seeds prevent recomputation. Extra seeds and `unclaimed_groups` also fail the audit. |

First `results` record from the failing report

```json
{
  "group": {
    "method": "A",
    "dataset": "D",
    "split": "test",
    "metric": "accuracy"
  },
  "missing": [],
  "extra": [
    1
  ],
  "issues": [
    "seed_set_mismatch"
  ],
  "mean_computed": "83.00",
  "sd_computed": "1.41"
}
```

## CLI reference

| Argument | Behavior |
|---|---|
| `bundle` | UTF-8 JSON file up to 16,000,000 bytes. Rejects duplicate keys and nonfinite numbers. |
| `--summary` | Print a one-line verdict and counts. |
| `--json` | Print the full report. This is the default. |
| `--version` | Show the release version. |
| `-h, --help` | List options and usage. |

| Exit | Meaning |
|---|---|
| `0` | Control passed or the requested help or version was displayed. |
| `1` | A valid run produced findings. |
| `2` | Invalid arguments, data or input file. |

## Scope and limits

The receipt defines the comparison universe. A run missing from both inputs is invisible. Win, tie and loss counts are descriptive and carry no significance test.

## Development and verification

Use a fresh environment and a clean `dist/` directory. [CI](.github/workflows/ci.yml) covers Python 3.11 and 3.12 on Linux, Windows and macOS.

```bash
python -m pip install build "ruff==0.17.8"
ruff check .
ruff format --check .
python -m build
python tools/check_release.py --install
python -m unittest discover -s tests -v
```

The [release check](tools/check_release.py) runs the installed command from a temporary directory. To regenerate the original plot separately, install `matplotlib` and run `python assets/render_demo.py`. This writes `demo.png` and `fixture-chart.svg` under `assets/`.

[Changelog](CHANGELOG.md) · [GitHub Actions](https://github.com/llwwx/EvalReceiptDiff/actions/workflows/ci.yml)

## License

[0BSD](LICENSE)
