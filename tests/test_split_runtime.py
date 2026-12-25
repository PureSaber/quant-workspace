import hashlib
import importlib.util
import json
from graphlib import CycleError
from pathlib import Path

import pytest

PROFILE = Path(__file__).resolve().parents[1] / "profiles/etf-daily"
spec = importlib.util.spec_from_file_location("etf_bootstrap", PROFILE / "bootstrap.py")
bootstrap = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bootstrap)


def test_complete_and_distinct_stacks():
    stacks = []
    for manifest, lock, names in (
        ("stack.json", "requirements.lock", bootstrap.MODULES),
        ("paper-stack.json", "paper.lock", bootstrap.PAPER_MODULES),
    ):
        stack = json.loads((PROFILE / manifest).read_text(encoding="utf-8"))
        assert (
            stack["requirements_sha256"]
            == hashlib.sha256((PROFILE / lock).read_bytes()).hexdigest()
        )
        assert set(stack["repositories"]) == set(names)
        assert all(
            bootstrap.re.fullmatch("[a-f0-9]{40}", sha) for sha in stack["repositories"].values()
        )
        stacks.append(stack["repositories"])
    assert stacks[0]["quant-execution"] != stacks[1]["quant-execution"]


def test_runtime_graph_excludes_dev_edges_and_rejects_cycles(tmp_path, monkeypatch):
    lock = tmp_path / "requirements.lock"
    lock.write_text("", encoding="utf-8")
    graph = {"quant-lab": ["quant-factors; extra == 'dev'"], "quant-factors": ["quant-lab"]}
    monkeypatch.setattr(bootstrap.importlib.metadata, "requires", graph.get)
    bootstrap.check_runtime(graph, lock)
    graph["quant-lab"] = ["quant-factors"]
    with pytest.raises(CycleError):
        bootstrap.check_runtime(graph, lock)
    graph["quant-lab"] = ["quant-other"]
    with pytest.raises(ValueError, match="unpinned"):
        bootstrap.check_runtime(graph, lock)


def test_reject_version_drift(tmp_path, monkeypatch):
    lock = tmp_path / "requirements.lock"
    lock.write_text("packaging==0.0.0\n", encoding="utf-8")
    with pytest.raises(ValueError, match="differs from lock"):
        bootstrap.check_runtime({}, lock)
