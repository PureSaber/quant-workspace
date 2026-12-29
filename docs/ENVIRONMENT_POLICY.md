# 量化运行环境管理

[平台范围](../configs/platform.workspace.yaml) · [分组规则](../configs/runtime.yaml) · [依赖比较](../configs/dependency-policy.yaml) · [独立环境检查与重建](RUNTIME_READINESS.md)

## 新研究从哪里开始

1. 从平台清单确定项目和源码版本。先查本机登记表和最近一次检查结果。新研究优先验证已登记的研究环境。每次回测直接复用已通过相应项目测试的入口。
2. 比较 Python 范围、解释器与平台架构、依赖锁、Git 来源、工作区源码版本、二进制包和启动时的有效导入路径。依赖、来源或应用约束冲突时使用隔离环境。将试验所需版本写进独立锁文件。
3. 生产应用使用各自的固定版本和入口。允许共用下载缓存。不要在正在使用的环境内升级，也不要把不同安装中的可写包目录互相链接。用户研究和外部代码保持隔离。
4. 先在候选入口检查依赖、导入及离线业务回放，验证账本、预测或关键输出，与原入口比对。上线还要检查实际运行进程及回退入口。检查过程中不切换指针、不触发定时任务。
5. 退役前核对应用映射、脚本、调度、进程、转接环境、历史回滚和恢复演练。保留可重建的源码提交、依赖锁、Python 与平台版本、所需构建材料和验收记录。仅当已无调用、恢复验证通过且退役范围获准时移除旧目录。

## 迁移和退役验收

1. 在变更窗口重新采集进程、服务启动配置、脚本和定时任务。按实际路径追踪目录联接、转接环境和 `.pth` 依赖。另列未运行的回退版本、冻结研究与独立项目。登记表中没有调用方的目录仍然需要逐项核对。
2. 使用候选解释器运行应用自己的离线回放，至少覆盖一次完整输出和读回。对需要 Git 提交号的应用，核对已安装包的 `direct_url.json` 中的 `vcs_info.commit_id`、目标提交和实际代码。wheel 的哈希和清单中的源码提交不能替代安装器生成的 Git 来源记录。需要时从核实过的 Git 提交安装，再对照原环境生成的报告和版本标识。
3. 先切换一处入口，核对实际父子进程、后台工作进程、队列及数据摘要。服务检查通过后再次检查后台进程和监控重启次数。按原计划验证下一轮任务，避免为测试重复生成业务记录。
4. 退役时记录原路径、解释器、依赖来源、恢复材料及摘要。在独立目录演练恢复并检查文件内容。虚拟环境可能包含绝对路径，异地解压只能验证文件恢复，原路径恢复后还要复核解释器和业务输出。
5. 清理前确认目录内容与核准清单一致，排除仍被引用的依赖和回退入口。清理后重跑登记检查，比较原有调用链。分别记录移除的逻辑字节、留存的恢复包和磁盘空间变化。机器级清单与归档留在受控的本地目录。

## 分配规则

`configs/runtime.yaml` 覆盖全部平台项目，每个项目恰好出现一次。分组描述默认维护方式。同一仓库用于自动化或 Studio 时，仍按具体部署保留其生产隔离和固定版本。日常维护配置与历史 M8 发布清单各自独立。

| 组 | 默认用途 | 复用方式 |
|---|---|---|
| research | 因子、策略、工作区工具和日常分析 | 先核对同组已验收入口 |
| production | 服务、流水线、风险和模拟账户 | 按应用及发布版本隔离，独立回滚 |
| specialized | 衍生品、专用数据和模型工具 | 在同组内比较依赖，冲突时独立安装 |
| records | 基础设施说明和研究记录 | 默认不分配应用解释器 |

团队维护相对分组、Python 版本范围、各仓库自身的锁文件以及 [关键包清单](../configs/dependency-policy.yaml)。后者控制展示哪些版本差异。单机只配置实际根目录，建议在根目录下分别管理 `research`、`production`、`specialized`、`experiments`、`cache`、`manifests` 和可选的 `python`。临时实验记录负责人、用途、来源和到期复核时间。登记表、机器路径、进程快照和输出只在本机保存。

## 只读使用

在装有工作区依赖的终端运行。以下以 PowerShell 为例，三个变量都来自本机。源码布局使用仓库根目录下的 src，未安装新命令时可用 `python -m quant_workspace.cli` 代替 `quant-workspace`。

```powershell
quant-workspace --config configs/platform.workspace.yaml --root $env:QUANT_WORKSPACE_ROOT runtime-plan --policy configs/runtime.yaml --runtime-root $env:QUANT_RUNTIME_ROOT
quant-workspace runtime-inventory --registry $env:QUANT_RUNTIME_REGISTRY
```

`runtime-plan` 校验范围、读取主锁并列出候选目录。根目录必须是绝对路径，命令不会创建目录。主锁默认为 `requirements.lock`，可指定仓库根目录中的单个其他锁。不得用一个场景的主锁覆盖该仓其他专项锁。分组缺项、重复、未知项目、越界锁路径、允许生产合并的规则会被拒绝。输出中的 `python` 是规划范围，实际解释器需另行核验。

- `lock_parsed` 仅确认现有解析器接受锁的语法。相同组内的完整锁文件 SHA-256 一致才进入候选。候选仍需检查项目源码和依赖来源。版本列表保留条件标记，并非当前平台一定安装的版本。
- `lock_review` 需检查未锁定依赖、Git 标签等。先核对上游提交及兼容性，再在原仓修订。禁止把浮动来源默认为固定版本。
- `lock_missing`、`checkout_missing` 与 `no_runtime` 分别表示主锁缺失、检出缺失和无需常设解释器。成功产生计划返回 0，逐行查看状态。无效输入返回 2。

`runtime-inventory` 的登记表示例如下。将路径换成本机绝对路径。每个被引用的虚拟环境单独登记，调用方名称需唯一。Windows 通常使用 Scripts/python.exe，POSIX 通常使用 bin/python。

```json
{
  "schema": "quant.runtime-registry/v1",
  "environments": ["/opt/runtime/research/sample"],
  "callers": {"studio/sample": "/opt/runtime/research/sample/bin/python"}
}
```

检查器只读 pyvenv.cfg、dist-info 目录名称和 .pth 文本。它追踪普通路径行、字面量 site.addsitedir 以及 Studio 的 sys.path 前置列表，不执行目标解释器或 .pth 代码。只对可信本地目录使用。直接和间接引用都保留，环形引用不会重复计算。动态导入、嵌套 .pth 是否实际执行、运行时覆盖、包文件完整性和导入优先级还需实际验证。相同元数据组只比较 Python 版本与直接安装的包名和版本，不能据此删环境。

已登记的调用链出现问题时仍输出报告并返回 2。未被引用的环境单独显示问题。返回 0 仅表示登记的调用链通过本次静态检查。未登记、历史和故障入口不能视作已退役。对仓库内的独立检出继续用 [doctor](RUNTIME_READINESS.md) 检查提交、锁与安装元数据。它对仓库目录有约束，外置环境用登记表跟踪，生产交付仍需原有验收。

## 变更与测试

新增平台仓库时同步修改分组和必要的锁文件映射。新增本机调用方时更新本机登记表，不提交绝对路径。运行 `python -m pytest -q tests/test_runtime_audit.py tests/test_runtime_readiness.py tests/test_capabilities.py tests/test_loader.py`。本阶段两个命令仅提供盘点和规划，安装、实际迁移、自动清理均不在其执行范围。

## 从共享缓存离线重建候选环境

[runtime_cache.py](../tools/runtime_cache.py) 使用标准库启动，独立于仓库内的 bootstrap-env。使用具备相同版本、实现和架构的 Python，在工作树根目录执行。先从可信交付记录核对清单本身的摘要。使用本机维护的物理根目录和清单路径。

```powershell
python -I -B tools/runtime_cache.py plan --root $env:QUANT_RUNTIME_ROOT --manifest $manifest
python -I -B tools/runtime_cache.py create --root $env:QUANT_RUNTIME_ROOT --manifest $manifest --trial check-01
python -I -B tools/runtime_cache.py verify --root $env:QUANT_RUNTIME_ROOT --manifest $manifest --trial check-01
```

- `plan` 在写入前检查平台、Python 精确版本、uv 二进制和所有 wheel 的 SHA-256。未指定 `--trial` 时使用清单的候选路径，指定后使用 experiments 下的独立目录。先建好所选分组的父目录。
- `create` 只对新目录操作。工具使用已安装的 Python 和固定 uv，禁用索引、联网下载、隐式依赖解析和持久解包缓存。环境使用独立文件。缓存以完整哈希分目录，允许同名同版本、不同源码提交的 wheel 共存。失败目录留作排查，重新演练时用新名称。
- `verify` 和建成后的自动检查均对照直接安装的全部包名和版本、解释器、平台及依赖关系。标有 source 的自研 wheel 另核对包目录内的 Python 和原生代码文件。数据文件、运行时覆盖和实际业务输出需在应用侧验收。工具不切换工作台、调度入口或账户。

本机清单的 schema 为 `quant.wheel-set/v1`。字段包括 profile（research、production 或 specialized 下的单个目录名）、implementation、python、platform、uv（version 和 sha256）、wheels。每个 wheel 记录 name、version、file、size、sha256。自研包还应记录 source 的完整提交号，外部包记录原始来源。保留项目主锁摘要及验证回执。存储布局为 `cache/wheels/<sha256>/<file>` 和 `tools/uv-<version>/uv.exe`（Windows）。迁移机器时同时核对基础解释器，单独复制虚拟环境无法保证重建。

回归命令为 `python -m pytest -q tests/test_runtime_cache.py tests/test_runtime_audit.py`。候选通过回放后，在迁移阶段按部署流程更新服务映射。
