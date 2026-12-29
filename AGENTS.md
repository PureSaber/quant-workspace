# quant-workspace

Central path resolver for the PureSaber quant multi-repo stack.

## 选择范围

- 日常维护使用 [平台清单](configs/platform.workspace.yaml)，非相邻布局设置 `QUANT_WORKSPACE_ROOT`。历史桌面配置和 14 仓 M8 清单分别保留各自口径。
- 变更目录或能力数据时同步核对 `src/quant_workspace/capabilities.json` 的来源路径，运行 `python -m pytest -q tests/test_capabilities.py tests/test_loader.py`。
- 环境检查从 [运行环境指引](docs/RUNTIME_READINESS.md) 的只读 doctor 开始。Studio 交付使用独立配置；记录激活指针与实际服务进程的区别。
- 新研究先查[环境管理规范](docs/ENVIRONMENT_POLICY.md)与已有调用方。外置环境用 runtime-inventory 追踪，runtime-plan 比较主锁。优先复用已通过本项目验收的入口。新增平台项目同步更新 configs/runtime.yaml 并运行 tests/test_runtime_audit.py。机器登记表留在本地，保留生产隔离与回滚入口。
- 复建外置候选环境使用 tools/runtime_cache.py 和可信本地清单。先 plan 再在新目录 create 与 verify，按应用运行离线验收。候选目录与正式绑定分开登记。

## Commands

```bash
pip install -e ".[dev]"
quant-workspace --config configs/platform.workspace.yaml show
quant-workspace --config configs/platform.workspace.yaml capabilities --inventory
quant-workspace --config configs/platform.workspace.yaml path a-share-multifactor outputs
pytest -q
ruff check src tests
```

## Related

- [quant-pipeline](../quant-pipeline)
- [quant-lab](../quant-lab)
- [quant-research-notes](../quant-research-notes)
