# 跨仓调用与安装依赖

2026-12-28 · [日常平台清单](../configs/platform.workspace.yaml) · [能力与研究关系](../src/quant_workspace/capabilities.json) · [投研流程与结果核对](https://github.com/PureSaber/quant-research-notes/blob/main/repos.md)

## 先按任务查输入

能力清单的 `relationships` 记录研究过程中的单向联系。读取文件或复用函数时，从提供方指向使用方。发起命令时，从调用方指向执行方。具体传递的文件、函数或命令见 `contract`。

| 任务 | 联系方式 | 核对位置 |
|---|---|---|
| 多因子选股 | 量选导入 `quant-factors` 的核心函数，按本仓配置定方向、合成分数、回放交易 | 在量选环境运行 `python -m quant_factors.cli list --json`，再看账户的 `standard/v2/` |
| 独立历史回放 | `quant-strategy-adapters` 的研究脚本复用数据快照、选股、组合与成交工具，按场景单独准备环境 | 从仓内 `research/README.md` 选择入口。先核对信号可见时间和成本，再对照基准净值。日常模拟任务仍走原流程。 |
| 市场状态与择时 | `quant-regime` 导出历史或快照，`quant-timing` 用 `regime.combine=cap` 限制仓位 | 历史看 `position_history.csv`，最新目标看 `decision.json`。模拟盘按信号日核对已发布仓位的日期 |
| 组合研究 | `quant-cta/sleeves.py` 对齐 A 股、期货和加密策略净值，调用 `quant-portfolio` 配权 | 比较相邻周五的有效样本、权重与风险贡献 |
| Studio 组合页 | Studio 调用 `quant-portfolio/scripts/studio_replay.py`，按任务读取 CTA、加密研究文件或复用 `stock_trend` 的标签和分折函数 | [组合输入与配置](https://github.com/PureSaber/quant-portfolio/blob/main/docs/STUDIO_REPLAY.md) |
| 模拟账户 | `quant-pipeline` 按每日模拟配置调用状态、模拟、风控和实验索引工具 | 用 `nav.csv` 与 `alerts.json` 核对评估日期。首日输出报告时跨日风险仍可为 `unavailable` |
| 研究复核 | `quant-lab` 索引标准产物，`quant-agent` 按项目适配器生成复盘报告 | Lab 看运行清单与类型，复盘看 `review_manifest.json` 和实验笔记 |

## 再按运行环境查依赖

下表按使用方列出默认分支根目录 `pyproject.toml` 的 `project.dependencies` 和 `project.optional-dependencies` 中属于 29 仓的直接引用。组名对应可选安装项。同一依赖在不同仓可能固定到不同提交，复现时使用各仓锁文件及对应解释器。

| 使用方及声明 | 直接依赖 | 可选组与依赖 |
|---|---|---|
| [a-share-multifactor](https://github.com/PureSaber/a-share-multifactor/blob/main/pyproject.toml) | quant-data-kit、quant-factors、quant-execution、quant-lab、quant-portfolio、quant-risk-monitor | — |
| [quant-agent](https://github.com/PureSaber/quant-agent/blob/master/pyproject.toml) | quant-factors、quant-lab、quant-workspace | — |
| [quant-crypto-basis](https://github.com/PureSaber/quant-crypto-basis/blob/main/pyproject.toml) | quant-data-kit、quant-execution、quant-lab | — |
| [quant-execution](https://github.com/PureSaber/quant-execution/blob/main/pyproject.toml) | quant-data-kit | — |
| [quant-factors](https://github.com/PureSaber/quant-factors/blob/main/pyproject.toml) | quant-data-kit | `research` → quant-lab<br>`dev` → quant-lab |
| [quant-fund](https://github.com/PureSaber/quant-fund/blob/main/pyproject.toml) | quant-lab、quant-data-kit | — |
| [quant-futures-spread](https://github.com/PureSaber/quant-futures-spread/blob/main/pyproject.toml) | quant-data-kit、quant-execution、quant-lab | — |
| [quant-hk-equity](https://github.com/PureSaber/quant-hk-equity/blob/main/pyproject.toml) | quant-data-kit、quant-execution、quant-factors、quant-lab | — |
| [quant-lab](https://github.com/PureSaber/quant-lab/blob/main/pyproject.toml) | quant-data-kit | `rolling-research` → quant-data-kit、quant-factors |
| [quant-options](https://github.com/PureSaber/quant-options/blob/main/pyproject.toml) | quant-data-kit、quant-execution | — |
| [quant-paper-sim](https://github.com/PureSaber/quant-paper-sim/blob/main/pyproject.toml) | quant-execution | — |
| [quant-pipeline](https://github.com/PureSaber/quant-pipeline/blob/main/pyproject.toml) | quant-data-kit、quant-lab、quant-factors、quant-workspace | `research` → quant-agent、a-share-multifactor、quant-report-hub |
| [quant-portfolio](https://github.com/PureSaber/quant-portfolio/blob/main/pyproject.toml) | quant-data-kit、quant-execution | — |
| [quant-regime](https://github.com/PureSaber/quant-regime/blob/main/pyproject.toml) | — | `financial-data` → quant-data-kit |
| [quant-report-hub](https://github.com/PureSaber/quant-report-hub/blob/main/pyproject.toml) | quant-lab | `financial-data` → quant-data-kit |
| [quant-risk-monitor](https://github.com/PureSaber/quant-risk-monitor/blob/main/pyproject.toml) | quant-data-kit、quant-execution | — |
| [quant-studio](https://github.com/PureSaber/quant-studio/blob/main/pyproject.toml) | quant-data-kit | `isolation` → quant-pipeline |
| [quant-swaps](https://github.com/PureSaber/quant-swaps/blob/main/pyproject.toml) | quant-execution | — |
| [quant-us-equity](https://github.com/PureSaber/quant-us-equity/blob/main/pyproject.toml) | quant-lab、quant-data-kit、quant-execution、quant-factors | — |

`quant-data-kit`、`quant-stat-arb`、`quant-strategy-adapters`、`quant-timing`、`quant-workspace`、`sklearn-stock-trend` 的项目声明中没有其他平台仓的直接依赖。`quant-cta`、`quant-crypto-research`、`quant-infra-workspace` 和 `quant-research-notes` 按各自的脚本、环境或文档运行，根目录没有 `pyproject.toml`。

例如，`quant-stat-arb` 的配对风险实验从相邻源码加载因子和市场状态函数，依赖准备见[实验说明](https://github.com/PureSaber/quant-stat-arb/blob/main/docs/PAIR_RISK.md)。配置研究环境时还要核对具体实验的脚本与输入。

## 维护方法

增加入口或改变文件格式时，核对能力清单中的 `entrypoints`、`contracts`、`evidence` 和对应关系。调整 Python 依赖时，在上表核对包名、可选组和声明链接。运行 `quant-workspace --config configs/platform.workspace.yaml capabilities --inventory` 检查本地仓库与证据文件。M8 发布成员与提交单独由固定清单管理。
