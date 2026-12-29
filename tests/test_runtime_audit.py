import json
from pathlib import Path

import pytest
import yaml

from quant_workspace.cli import main
from quant_workspace.loader import load_workspace
from quant_workspace.runtime_inventory import inventory
from quant_workspace.runtime_plan import plan


def env(path):
    path.mkdir()
    (path / "pyvenv.cfg").write_text(
        f"version = 3.12.10\nhome = {path.parent}\ninclude-system-site-packages = false\n",
        encoding="utf-8",
    )
    (path / "Scripts").mkdir()
    (path / "Scripts/python.exe").touch()
    site = path / "Lib/site-packages"
    site.mkdir(parents=True)
    return site


def registry(tmp_path, *roots):
    file = tmp_path / "registry.json"
    file.write_text(
        json.dumps(
            {
                "schema": "quant.runtime-registry/v1",
                "environments": list(map(str, roots)),
                "callers": {"A": str(roots[0] / "Scripts/python.exe")},
            }
        )
    )
    return file


def test_inventory_traces_studio_without_executing(tmp_path, capsys):
    launcher = tmp_path / "launcher"
    base = tmp_path / "base"
    site = env(launcher)
    sources = env(base)
    (sources / "Some_Pkg-1.0.dist-info").mkdir()
    trap = tmp_path / "side-effect"
    (site / "00_studio.pth").write_text(
        f"import site,sys; site.addsitedir({str(sources)!r}); sys.path[:0]=[{str(tmp_path)!r}]\n"
        f"import os; open({str(trap)!r},'w').close()\n",
        encoding="utf-8",
    )
    (sources / "studio.pth").write_text(str(site), encoding="utf-8")
    file = registry(tmp_path, launcher, base, launcher)
    args = ["runtime-inventory", "--registry", str(file)]
    assert main(args) == 0
    data = json.loads(capsys.readouterr().out)
    assert not trap.exists()
    assert len(data["environments"]) == 2
    assert data["bindings"][0]["uses"] == sorted([str(base.resolve()), str(launcher.resolve())])
    assert data["environments"][0]["packages"] == ["some-pkg==1.0"]
    (sources / "lost.pth").write_text("does-not-exist\n")
    assert main(args) == 2
    assert "pth_target_missing" in json.loads(capsys.readouterr().out)["bindings"][0]["issues"]


def test_inventory_missing_external_and_bad_inputs(tmp_path):
    path = tmp_path / "a"
    other = tmp_path / "b"
    site = env(path)
    outside = env(other)
    (site / "x.pth").write_text(str(outside) + "\nimport invalid(\n", encoding="utf-8")
    file = registry(tmp_path, path)
    assert inventory(file)["bindings"][0]["issues"] == ["unregistered_site"]
    file = registry(tmp_path, path, other, tmp_path / "missing")
    for s in (site, outside):
        (s / "x-1.1.dist-info").mkdir()
    data = inventory(file)
    assert len(data["same_metadata"]) == 1
    assert "config_missing" in data["environments"][-1]["issues"]
    cfg = json.loads(file.read_bytes())
    cfg["callers"]["B"] = str(tmp_path / "unknown")
    file.write_text(json.dumps(cfg))
    assert "unregistered_interpreter" in inventory(file)["bindings"][-1]["issues"]
    file.write_text("{}")
    assert main(["runtime-inventory", "--registry", str(file)]) == 2
    with pytest.raises(ValueError):
        inventory(registry(tmp_path, Path("relative")))


@pytest.fixture
def policy(tmp_path):
    cfg = tmp_path / "platform.yaml"
    names = ["a", "b", "live", "docs", "c", "d"]
    for name in names:
        path = tmp_path / name
        path.mkdir()
        if name not in {"c", "docs"}:
            (path / "requirements.lock").write_text("numpy==2.1\n" if name != "d" else "numpy>=2\n")
    cfg.write_text(yaml.safe_dump({"root": ".", "projects": {n: {} for n in names}}))
    rules = tmp_path / "dependency-policy.yaml"
    rules.write_text(
        "schema: quant.dependency-policy/v1\nreview_groups: [research]\nkey_packages: [numpy]\n"
    )
    source = tmp_path / "runtime.yaml"
    source.write_text("""schema: quant.runtime-policy/v1
python: '>=3.12,<3.13'
groups:
  research: [a,b]
  production: [live]
  specialized: [c,d]
  records: [docs]
""")
    return cfg, source, tmp_path / "runtime"


def test_plan_compares_locks_without_changing_live(policy, capsys):
    cfg, source, root = policy
    assert (
        main(
            [
                "--config",
                str(cfg),
                "--root",
                str(root.parent),
                "runtime-plan",
                "--policy",
                str(source),
                "--runtime-root",
                str(root),
            ]
        )
        == 0
    )
    data = json.loads(capsys.readouterr().out)
    assert data["same_lock_candidates"] == [["a", "b"]]
    assert data["key_packages"]["numpy"]["==2.1"] == ["a", "b", "live"]
    states = {r["project"]: r["status"] for r in data["projects"]}
    assert states["c"] == "lock_missing" and states["d"] == "lock_review"
    assert states["docs"] == "no_runtime"
    assert not data["activation"] and not root.exists()


@pytest.mark.parametrize("mutation", ["omit", "duplicate", "traverse", "production", "relative"])
def test_plan_rejects_invalid_coverage_or_sharing(policy, mutation):
    cfg, source, root = policy
    profile = yaml.safe_load(source.read_bytes())
    if mutation == "omit":
        profile["groups"]["production"] = []
    elif mutation == "duplicate":
        profile["groups"]["production"].append("a")
    elif mutation == "traverse":
        profile["locks"] = {"a": "../requirements.lock"}
    elif mutation == "production":
        (source.parent / "dependency-policy.yaml").write_text(
            "schema: quant.dependency-policy/v1\nreview_groups: [production]\nkey_packages: []"
        )
    else:
        root = Path("relative")
    source.write_text(yaml.safe_dump(profile))
    with pytest.raises(ValueError):
        plan(load_workspace(cfg, root_override=cfg.parent), source, root)


def test_real_policy_covers_platform_without_requiring_sibling_repos(tmp_path):
    config = Path(__file__).resolve().parents[1] / "configs"
    ws = load_workspace(config / "platform.workspace.yaml", root_override=tmp_path)
    data = plan(ws, config / "runtime.yaml", tmp_path / "runtimes")
    assert {row["project"] for row in data["projects"]} == set(ws.projects)
    assert all(row["status"] == "checkout_missing" for row in data["projects"])
