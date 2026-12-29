"""Offline cache contract tests using inert files only."""

import json
import os
import runpy
import sys
import sysconfig
import zipfile
from pathlib import Path

import pytest

tool = runpy.run_path(str(Path(__file__).parents[1] / "tools/runtime_cache.py"))
run = tool["run"]
sha = tool["digest"]


@pytest.fixture
def example(tmp_path):
    base = tmp_path.resolve()
    toolpath = base / "tools/uv-1.0.0" / ("uv.exe" if os.name == "nt" else "uv")
    toolpath.parent.mkdir(parents=True)
    toolpath.write_bytes(b"never run")
    src = base / "demo-1-py3-none-any.whl"
    with zipfile.ZipFile(src, "w") as z:
        z.writestr("demo/main.py", "v=1")
        z.writestr("demo-1.dist-info/METADATA", "Version: 1")
    wheel = base / "cache/wheels" / sha(src) / src.name
    wheel.parent.mkdir(parents=True)
    src.rename(wheel)
    data = {
        "schema": "quant.wheel-set/v1",
        "profile": "research/sample",
        "python": sys.version.split()[0],
        "implementation": sys.implementation.name,
        "platform": sysconfig.get_platform(),
        "uv": {"version": "1.0.0", "sha256": sha(toolpath)},
        "wheels": [
            {
                "name": "demo",
                "version": "1",
                "file": wheel.name,
                "sha256": sha(wheel),
                "size": wheel.stat().st_size,
            }
        ],
    }
    file = base / "manifest.json"
    file.write_text(json.dumps(data))
    return base, file, wheel


def test_preview_is_offline_and_existing_target_never_overwritten(example):
    root, file, _ = example
    target = root / "research/sample"
    assert run(root, file, "plan")["target"] == str(target)
    assert not target.exists()
    target.mkdir(parents=True)
    sentinel = target / "keep"
    sentinel.write_text("original")
    with pytest.raises(FileExistsError):
        run(root, file, "create")
    assert sentinel.read_text() == "original"
    assert run(root, file, "plan", "rebuild")["target"] == str(root / "experiments/rebuild")


@pytest.mark.parametrize("issue", ["traversal", "duplicate", "wheel", "uv", "platform", "trial"])
def test_invalid_input_stops_before_writes(example, issue):
    root, file, wheel = example
    data = json.loads(file.read_bytes())
    if issue == "traversal":
        data["profile"] = "production/../outside"
    elif issue == "duplicate":
        data["wheels"] *= 2
    elif issue == "wheel":
        wheel.write_bytes(b"x" * wheel.stat().st_size)
    elif issue == "uv":
        data["uv"]["sha256"] = "0" * 64
    elif issue == "platform":
        data["platform"] = "different"
    file.write_text(json.dumps(data))
    with pytest.raises(ValueError):
        run(root, file, "create", "../outside" if issue == "trial" else None)
    assert not (root / "research").exists()


def test_source_drift_despite_matching_versions(example):
    root, _, wheel = example
    module = root / "demo/main.py"
    module.parent.mkdir()
    module.write_text("v=1")
    tool["check_source"](root, wheel)
    module.write_text("v=2")
    with pytest.raises(ValueError, match="Installed code"):
        tool["check_source"](root, wheel)
