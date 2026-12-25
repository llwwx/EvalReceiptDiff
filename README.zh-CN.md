<p align="center">
  <img src="assets/banner.zh-CN.svg" alt="EvalReceiptDiff · 评估  /  种子明细" width="960">
</p>

<h1 align="center">EvalReceiptDiff</h1>

<p align="center"><strong>报告中的均值到底用了哪些运行？</strong></p>

<p align="center"><img src="assets/badges.zh-CN.svg" alt="Python 3.10+ · 运行依赖 0 · 版本 0.2.1 · Ruff 0.17.8 · 许可 0BSD" width="540"></p>

<p align="center"><a href="README.md">English</a> · <strong>简体中文</strong> · <a href="examples/">示例</a> · <a href="tests/">测试</a></p>

[快速开始](#快速开始) · [集成方式](#集成方式) · [输入与输出](#输入与输出) · [命令行参考](#命令行参考) · [适用范围与限制](#适用范围与限制) · [开发与验证](#开发与验证)

## 为什么使用 EvalReceiptDiff

三个准确率分别为 `.80`、`.82`、`.84`。反例报告的是 `83.00 ± 1.41` 个百分点。它与种子 2、3 的统计值完全一致，原始记录里却还有种子 1。

- 汇总表悄悄漏掉了分数最低的一次运行。
- 小数比例直接和百分数比较，差了 100 倍。
- 两种方法使用的种子集合不同，却被拿来做配对比较。

![准确率百分数与样本标准差](assets/concept.zh-CN.svg)

## 快速开始

在仓库根目录运行，使用 Python 3.10+ · 仅需标准库。

```bash
python -m pip install .
evalreceiptdiff examples/safe.json --summary
python -m evalreceiptdiff examples/safe.json --json
```

下面直接运行源码中的反例，预期退出码为 `1`。去掉 `--summary` 即可获得完整 JSON 报告。

```bash
python evalreceiptdiff.py examples/broken.json --summary
```

![实测命令行输出与退出码 · EvalReceiptDiff](assets/demo.zh-CN.svg)

[通过报告](examples/safe-report.json) · [失败报告](examples/broken-report.json) · [原始图表](assets/demo.png)。对照案例使用合成数据。

## 集成方式

按 `(method, dataset, split, metric)` 分组并核对种子集合。`percent` 先乘 100，样本标准差使用分母 `n − 1`，最后用 `ROUND_HALF_UP` 舍入。配对统计要求两边种子完全匹配，差值按原始单位计算左减右。

```python
import json
from pathlib import Path
from evalreceiptdiff import audit

bundle = json.loads(Path("examples/broken.json").read_text(encoding="utf-8"))
group = audit(bundle)["results"][0]
assert group["extra"] == [1]
assert group["mean_computed"] == "83.00"
```

在 CI 安装项目后加入下列步骤。接入实际任务时，请改用自己的输入。

```yaml
- name: Check EvalReceiptDiff control
  run: python -m evalreceiptdiff examples/safe.json --summary
```

## 输入与输出

| 字段 | 约束与含义 |
|---|---|
| `rows` | 分组字段均为非空字符串。组内每个整数 `seed` 只有一个 `value`，精确小数建议写成字符串。 |
| `claims` | 每组一项声明，包含至少两个不同的 `seeds`、`unit`（`native` 或 `percent`）、`mean`、`sd` 和 0 到 10 的 `decimals`。 |
| `comparisons` | 可选，给出左右方法 `left`、`right`、数据集、划分、指标、种子和 `direction`（`higher` 或 `lower`）。 |
| `results` | 缺种子时无法重算，额外种子或 `unclaimed_groups` 非空也会导致检查失败。 |

失败报告中 `results` 的第一项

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

## 命令行参考

| 参数 | 作用 |
|---|---|
| `bundle` | UTF-8 JSON 文件，最多 16,000,000 字节，拒绝重复键和非有限数。 |
| `--summary` | 输出一行结论和统计量。 |
| `--json` | 输出完整报告，默认采用此格式。 |
| `--version` | 显示版本号。 |
| `-h, --help` | 查看参数和用法。 |

| 退出码 | 含义 |
|---|---|
| `0` | 检查通过，或成功显示帮助、版本。 |
| `1` | 运行完成并发现问题。 |
| `2` | 参数、数据或输入文件无效。 |

## 适用范围与限制

核查范围由输入的明细决定。两边都未记录的运行无法被发现。胜、平、负次数仅作描述，不代表显著性检验。

## 开发与验证

请在独立环境中运行，并确保 `dist/` 为空。[CI](.github/workflows/ci.yml) 覆盖 Linux、Windows 和 macOS 上的 Python 3.11、3.12。

```bash
python -m pip install build "ruff==0.17.8"
ruff check .
ruff format --check .
python -m build
python tools/check_release.py --install
python -m unittest discover -s tests -v
```

[发布检查](tools/check_release.py) 会在临时目录中调用安装后的命令。若要单独重新生成原始图表，安装 `matplotlib` 后运行 `python assets/render_demo.py`，结果为 `assets/` 下的 `demo.png` 与 `fixture-chart.svg`。

[变更记录](CHANGELOG.md) · [GitHub Actions](https://github.com/llwwx/EvalReceiptDiff/actions/workflows/ci.yml)

## 许可证

[0BSD](LICENSE)
