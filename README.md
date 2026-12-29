# quant-workspace

[运行环境管理](docs/ENVIRONMENT_POLICY.md) · `runtime-inventory` 核对解释器、依赖来源和调用方，`runtime-plan` 按平台清单比较锁文件、列出复用候选。两个命令均只读。

[离线候选构建工具](tools/runtime_cache.py) 可从本机共享安装包缓存创建和核验独立环境。使用方法见[离线重建](docs/ENVIRONMENT_POLICY.md#从共享缓存离线重建候选环境)。

日常网页研究入口现为 [Quant Studio](https://github.com/PureSaber/quant-studio)，操作见 [日常指南](https://github.com/PureSaber/quant-studio/blob/main/DAILY_WORKFLOW.md)，最新访问与验收边界见 [阶段记录](https://github.com/PureSaber/quant-research-notes/blob/main/validation/workbench-20261010.md)。它连接各应用的独立环境，提供数据集、不可变方案、实验笔记与服务监护。下面的固定栈集成配置及历史验收继续独立保留，不等同于当前网页部署；当前阶段以工程可用性验收为主。

量化投研入口：[研究工作台](profiles/research-workbench/README.md)提供策略配方、因子筛选、历史数据预检、稳健性诊断、研究助手及四类策略模板；[验收记录](profiles/research-workbench/VALIDATION.md)列出测试与适用范围。

Central path resolver, immutable `StackManifest 1.0.0` producer, and strict `M7Certification 1.0.0` verifier for the PureSaber quant multi-repo stack. It eliminates hard-coded sibling paths and freezes the exact Git, package, dependency, schema, performance, and market-data evidence consumed by releases.

## 当前平台范围

日常开发和维护使用[29仓配置](configs/platform.workspace.yaml)。历史桌面配置保留旧项目；M8不可变发行仍使用原来的14仓配置。两者不能互换，当前HEAD也不会因仓库属于发行清单而自动获得认证。

```sh
quant-workspace capabilities
quant-workspace --config configs/platform.workspace.yaml capabilities --inventory
quant-workspace --config configs/platform.workspace.yaml show
```

[机器可读能力清单](src/quant_workspace/capabilities.json)列出每仓资产、功能、入口、产物、数据状态和证据。用 `capabilities` 查询跨仓传递的文件、函数或命令。准备运行环境时，查[跨仓调用与安装依赖](docs/RESEARCH_LINKS.md)中的直接依赖与可选安装组。更新研究入口时同步核对 `as_of` 和证据路径。

`--inventory`仅检查本地独立Git检出、精确HEAD、脏状态及证据文件存在性，不导入或执行仓库代码。缺仓、无提交、证据缺失或目录越界会返回非零状态；脏状态单列，不冒充源码缺失。结果始终明确`runtime_verified=false`、`integration_verified=false`、`market_data_certified=false`和`release_verified=false`。运行环境、真实数据、跨仓产物和历史发布需要各自的实际验收。

## Install

[平台状态检查](docs/PLATFORM_STATUS.md)将能力声明、当前源码、实际安装环境、指定组合验收、发布指针和 CI 作业结果放在同一份 JSON/HTML 中，分别标明检查范围。运行服务仍需由实际进程提供身份观测。

日常独立环境可使用 `runtime-profile` 固定提交与依赖锁，`doctor` 只读核对实际解释器和已安装依赖，`bootstrap-env` 预览或显式创建全新环境。完整步骤及认证边界见[环境检查与重建](docs/RUNTIME_READINESS.md)。这些命令不修改历史发行或已有环境。

工作台候选发布、全新目录准备、实际验收、CAS指针切换及allowlist迁移归档见[发布升级与迁移复现](docs/DELIVERY_AND_TRANSFER.md)。这些命令不会自动重启真实服务或回滚业务数据。

```bash
pip install -e ".[dev]"
```

## Usage

日常维护先在本仓根目录运行以下命令。默认按相邻仓库布局解析，`QUANT_WORKSPACE_ROOT` 可指定共同父目录。核对输出的项目目录、提交和缺失的证据路径。能力清单反映源码情况，实际解释器用 `doctor --profile` 检查。

```bash
quant-workspace --config configs/platform.workspace.yaml show
quant-workspace --config configs/platform.workspace.yaml path a-share-multifactor outputs
quant-workspace --config configs/platform.workspace.yaml capabilities --inventory
```

Studio 的模板执行使用各自解释器。环境交付页另读 `QUANT_STUDIO_DELIVERY_CONFIG`，所需工作区、解释器、源码根目录、环境声明与状态目录见 [Studio 环境交付说明](https://github.com/PureSaber/quant-studio/blob/main/docs/NEXT_RESEARCH_WORKFLOW.md)。先核对服务实际运行环境，发布指针变化不会自动重启网页。

### 兼容示例

下列命令使用 `default.workspace.yaml` 的旧范围和示例根目录；首次运行前请覆盖根路径。`desktop.workspace.yaml` 保留历史桌面布局。两者均不用于盘点当前 29 仓。

```bash
quant-workspace --config configs/default.workspace.yaml show
quant-workspace --config configs/default.workspace.yaml path a-share-multifactor outputs
quant-workspace --config configs/default.workspace.yaml lab-config --out ../quant-lab/configs/from-workspace.yaml
quant-workspace --config configs/default.workspace.yaml stack-manifest --mode audit --out stack-manifest.json
quant-workspace verify-stack stack-manifest.json
```

M7认证必须额外提供规范化、内容寻址且可本地复验的认证清单：

```bash
quant-workspace verify-m7-certification validation-logs/m7/m7-certification.json
```

该门禁要求数据标准化和完整撮合＋账本各有3次独立的1000万事件运行，逐次检查吞吐、16GiB峰值RSS和产物确定性；同时要求Binance/OKX双源Crypto L2连续30天真实市场认证及Python3.10/3.11/3.12 CI。国内L2只有fixture时清单最多为`rc-ready`，取得合法真实数据并通过同类证据后才可为`ga-ready`。

证据文件必须位于认证清单目录内、记录SHA-256、使用canonical JSON和闭合Schema。性能证据使用`puresaber.m7-benchmark-evidence@1.0.0`，必须把项目、源码commit、dirty状态、计时范围、三次指标及全部正确性断言与认证清单逐字段绑定。市场证据使用`puresaber.m7-market-data-evidence@1.0.0`，必须绑定来源commit、状态、供应商、能力、窗口、冻结stream集合、质量计数和归档恢复结果。哈希正确但内容为任意文本、Schema漂移或声明不一致时一律失败。

CI结果不信任认证清单中的自报字符串。验证器从严格的GitHub Actions运行URL提取run ID，并通过GitHub API核对仓库、固定M7工作流路径、run attempt、事件、精确`head_sha`、总体结论以及Python3.10/3.11/3.12三个成功job。每份性能和市场证据还必须由该精确run上传为名称绑定run attempt的独立GitHub Actions artifact；认证清单记录artifact ID及archive SHA-256，验证器在线核对artifact所属run、commit、名称、未过期状态和GitHub摘要，下载ZIP后只接受唯一的`evidence.json`且必须与本地证据逐字节一致。这样即使同时重写证据与清单并重新计算全部哈希，也不能借用无关的成功CI或其他attempt的产物。公开仓库的运行元数据可匿名核验；artifact下载通常需要`GH_TOKEN`或`GITHUB_TOKEN`。无法联网、artifact缺失/过期、工作流或运行不匹配、job不完整及摘要不一致时均fail closed。

Set `QUANT_WORKSPACE_ROOT=D:/projects` to override the `root` field in YAML.

Rebuild the cross-version lock with Python 3.10 so conditional dependencies required by the
oldest supported interpreter remain visible, then verify the lock as a closed dependency set:

```bash
python -m piptools compile --extra dev --build-deps-for editable \
  --allow-unsafe --strip-extras --resolver backtracking \
  --index-url https://pypi.org/simple --output-file requirements.lock pyproject.toml
python -m pip install --no-deps -r requirements.lock
python -m pip check
python -m pip install -e . --no-deps --no-build-isolation
python -m pip check
```

For the Cross-Asset & Multi-Frequency v2 release, use
`configs/v2.release.workspace.yaml`. It contains exactly 14 runtime repositories and resolves its
root relative to the checked-out sibling layout. Legacy or documentation-only projects remain in
the existing desktop/default configs but are excluded from the release manifest. The allowed schema
set is intentionally derived from the tagged repositories' declarations, so the manifest records
the complete canonical union without duplicating it in YAML.

```bash
quant-workspace --config configs/v2.release.workspace.yaml stack-manifest \
  --mode release --out ../validation-logs/m6/stack-manifest-v2.json
quant-workspace verify-stack ../validation-logs/m6/stack-manifest-v2.json
```

## Stack declarations

Each runnable repository declares release metadata in `pyproject.toml`. Lock files are repository-relative and must not escape the repository.
Static PEP 621 versions and setuptools dynamic versions backed by a literal module attribute are
read without importing or executing repository code; computed, missing, or path-escaping dynamic
versions fail closed as missing package metadata.

```toml
[tool.quant-workspace]
layer = "strategy"
schemas = [
  { id = "standard/v2", version = "2.0.0" },
]
lock-files = ["requirements.lock"]
```

Supported layers are `data`, `contract`, `execution`, `strategy`, `portfolio-risk`, `reporting`, and `orchestration`; a missing or unknown layer blocks release so dependency-direction checks cannot be bypassed. Internal dependencies are discovered from PEP 508 project dependencies, and malformed requirement strings are preserved as explicit audit errors instead of being ignored. Release mode accepts only a local, resolvable tag or a full 40-character commit and requires it to resolve to the dependency repository's recorded `HEAD`.

Workspace YAML may freeze the allowed schema set. If omitted, the union of repository declarations is recorded.

```yaml
allowed_schemas:
  - id: standard/v2
    version: 2.0.0
```

`audit` writes a deterministic manifest with exact warnings and always sets `release_ready=false`. `release` fails closed for dirty or untagged repositories, floating or mismatched internal references, missing targets, dependency cycles, missing layers, malformed PEP 508 requirements, missing schemas/locks, and path escape. The writer fsyncs a same-directory temporary file, publishes atomically, and never replaces an existing path. `verify-stack` accepts only the canonical JSON bytes emitted by the writer and rejects unknown top-level fields.

The v2 release config is a scope contract only: it never stores candidate commits or tags. Release
discovery reads those values from clean local repositories after their default-branch CI and
annotated tags have passed. Roll back the config by reverting its commit; never repair a manifest
by moving a historical tag or editing canonical JSON.

## Related

- [quant-pipeline](../quant-pipeline) — post-run orchestration
- [quant-lab](../quant-lab) — experiment index
- [quant-research-notes](../quant-research-notes) — architecture docs

衍生品研究安装与数据边界见 [独立研究环境](profiles/derivatives-research/README.md)。

经济比较、独立基准、预测/连续回放、修订、诊断与执行隔离见
[八项研究证据升级入口](profiles/evidence-research/README.md)。候选提交与实测状态在交付清单中分别记录。
