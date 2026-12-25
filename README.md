# EvalReceiptDiff

![Actual positive/negative fixture demo](assets/demo.png)

**Reconcile reported ML metrics against declared complete seed-level receipts.**

## Why
A polished mean ± standard deviation can conceal an omitted seed, a factor-of-100 unit mistake or population-vs-sample standard deviation. Require a declared seed set and reconcile with raw runs before release.

```sh
python evalreceiptdiff.py examples/broken.json
python evalreceiptdiff.py examples/safe.json
```
Manifest: rows raw {method,dataset,split,metric,seed,value}, claims {same four grouping keys,seeds,unit,mean,sd,decimals}. Raw values are in the same native unit; claim unit "native" or "percent" (*100), SD uses **sample** standard deviation, requires >=2 seeds. Decimal ROUND_HALF_UP to specified digits. Reports missing/extra rows, omitted claims and metric mismatches. Do not use duplicate claims as independent evidence. Does not validate upstream data or evaluate models. 中文：对每种方法、数据集、分割、指标的种子明细重算均值和样本标准差，拒绝漏报种子、单位错配和不一致四舍五入。

## Development

Run `python -m unittest discover -s tests -v` from this directory. Install from this checkout with `python -m pip install .` to use `evalreceiptdiff`. Not a published registry package. License: 0BSD.

## Release example

Actual CLI output is saved in `examples/safe-report.json` and `examples/broken-report.json`. The demos deliberately exercise positive and negative cases; these are synthetic fixtures, not performance benchmarks. Both exit codes are tested.

GitHub Actions builds the sdist and wheel on Linux, macOS and Windows (Python 3.11/3.12), installs the wheel and verifies the console entry point outside the source tree. Hosted CI has not run yet. For a local release check, use a fresh virtual environment: install `build`, run `python -m build`, then `python tools/check_release.py --install` and the tests from the repository root.

## v0.2.0 improvements

Optional comparisons records specify left/right method, dataset, split, metric, complete seeds and direction (higher/lower). Computes paired delta mean, sample SD, wins/ties/losses only on a complete matched seed set. No hypothesis test or performance claims. 新增严格配对比较，不允许不完整种子集悄悄进入差值统计。

### Regenerate the demonstration graphic

`python -m pip install matplotlib` then `python assets/render_demo.py`. The included PNG and editable SVG come from the saved local fixture reports, not invented benchmarks.
