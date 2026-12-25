"""Inspect pinned runtime edges without installing application extras or issuing releases."""

import argparse
import json
import re
import subprocess
from graphlib import TopologicalSorter
from pathlib import Path

import tomllib
import yaml
from packaging.requirements import Requirement
from packaging.utils import canonicalize_name

PROFILE = Path(__file__).resolve().parent


def read(name):
    return json.loads((PROFILE / name).read_text(encoding="utf-8"))


def audit(root, pins):
    graph = {}
    overrides = []
    for name, revision in pins.items():
        if not re.fullmatch(r"[a-z][a-z0-9-]+", name) or not re.fullmatch("[a-f0-9]{40}", revision):
            raise ValueError("Expected canonical project names and full commits")
        raw = subprocess.check_output(
            ["git", "-C", str(root / name), "show", f"{revision}:pyproject.toml"]
        )
        project = tomllib.loads(raw.decode("utf-8"))["project"]
        if canonicalize_name(project["name"]) != name:
            raise ValueError(f"{name}: package identity mismatch")
        graph[name] = set()
        for line in project.get("dependencies", []):
            req = Requirement(line)
            if req.marker and not req.marker.evaluate({"extra": ""}):
                continue
            target = canonicalize_name(req.name)
            if target.startswith("quant-") or target == "a-share-multifactor":
                if target not in pins:
                    raise ValueError(f"{name}: missing pin for {target}")
                graph[name].add(target)
                if req.url and not req.url.endswith("@" + pins[target]):
                    overrides.append({"consumer": name, "dependency": target, "pin": pins[target]})
    return {
        "order": list(TopologicalSorter({k: sorted(v) for k, v in graph.items()}).static_order()),
        "source_overrides": overrides,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-root", type=Path, required=True)
    args = parser.parse_args()
    apps = read("applications.json")
    groups = {
        "research": read("stack.json")["repositories"],
        "legacy": read("paper-stack.json")["repositories"],
    }
    scope = PROFILE.parents[1] / "configs/v2.release.workspace.yaml"
    required = set(yaml.safe_load(scope.read_text(encoding="utf-8"))["projects"])
    results = {}
    for group, pins in groups.items():
        if pins.keys() & apps[group].keys():
            raise ValueError(f"{group}: application replaces core pin")
        combined = {**pins, **apps[group]}
        results[group] = audit(args.source_root, combined)
        required.difference_update(combined)
    if required:
        raise ValueError(f"Missing projects: {sorted(required)}")
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
