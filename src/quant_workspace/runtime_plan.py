"""Read-only classification of the selected workspace and dependency lock sets."""

from __future__ import annotations

from collections import defaultdict
from pathlib import Path

import yaml
from packaging.specifiers import SpecifierSet
from packaging.utils import canonicalize_name

from quant_workspace.models import Workspace
from quant_workspace.runtime_readiness import digest, lock_requirements

GROUPS = {"research", "production", "specialized", "records"}


def _read(path: Path, schema: str) -> dict:
    obj = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(obj, dict) or obj.get("schema") != f"quant.{schema}/v1":
        raise ValueError(f"Invalid {schema} file")
    return obj


def _names(values: list) -> list[str]:
    if not isinstance(values, list) or not all(isinstance(v, str) and v for v in values):
        raise ValueError("Expected a list of names")
    return values


def plan(workspace: Workspace, policy: Path, runtime_root: Path) -> dict:
    """Map each project exactly once. No install, resolution or launch."""
    cfg = _read(policy, "runtime-policy")
    rules = _read(policy.with_name("dependency-policy.yaml"), "dependency-policy")
    groups = cfg["groups"]
    python = str(SpecifierSet(cfg["python"]))
    review = set(_names(rules["review_groups"]))
    keys = {canonicalize_name(k) for k in _names(rules["key_packages"])}
    if not python or not runtime_root.is_absolute() or not isinstance(groups, dict):
        raise ValueError("Expected Python range, absolute runtime root and groups")
    if set(groups) != GROUPS or not review <= {"research", "specialized"}:
        raise ValueError("Invalid groups or attempt to share production")
    projects = {}
    for group, names in groups.items():
        for name in _names(names):
            if (
                name in projects
                or Path(name).name != name
                or name in {".", ".."}
                or "\\" in name
                or ":" in name
            ):
                raise ValueError(f"Duplicate or invalid project: {name}")
            projects[name] = group
    delta = set(projects) ^ set(workspace.projects)
    overrides = cfg.get("locks", {})
    if delta or not isinstance(overrides, dict) or not set(overrides) <= set(projects):
        raise ValueError(f"Policy does not cover workspace: {sorted(delta)}")
    rows = []
    matches = defaultdict(list)
    packages = defaultdict(lambda: defaultdict(list))
    for name, group in sorted(projects.items()):
        repo = workspace.path(name)
        row = {"project": name, "group": group}
        rows.append(row)
        if not repo.is_dir():
            row["status"] = "checkout_missing"
            continue
        if group == "records":
            row["status"] = "no_runtime"
            continue
        lock = overrides.get(name, "requirements.lock")
        if (
            not isinstance(lock, str)
            or Path(lock).name != lock
            or not lock.endswith(".lock")
            or "\\" in lock
            or ":" in lock
        ):
            raise ValueError("Expected a repository-local lock file name")
        path = repo / lock
        if not path.resolve().is_relative_to(repo.resolve()):
            raise ValueError("Lock must stay within the checkout")
        row.update(lock=lock, proposed=str(runtime_root / group / name))
        if not path.is_file():
            row["status"] = "lock_missing"
            continue
        raw = path.read_bytes()
        row["sha256"] = digest(raw)
        try:
            pins = lock_requirements(raw.decode("utf-8-sig"), repo=repo)
        except ValueError:
            row["status"] = "lock_review"
            continue
        row["status"] = "lock_parsed"
        row["requirements"] = len(pins)
        if group in review:
            matches[group, row["sha256"]].append(name)
        for pin in pins:
            key = canonicalize_name(pin.name)
            if key in keys and not pin.url:
                spec = str(pin.specifier)
                if pin.marker:
                    spec += f" if {pin.marker}"
                packages[key][spec].append(name)
    return {
        "schema": "quant.runtime-plan/v1",
        "python": python,
        "projects": rows,
        "same_lock_candidates": [v for v in matches.values() if len(v) > 1],
        "key_packages": dict(packages),
        "activation": False,
    }
