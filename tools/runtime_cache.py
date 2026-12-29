"""Build an unbound venv from a trusted local quant.wheel-set/v1 manifest."""

from __future__ import annotations

import argparse
import hashlib
import importlib.metadata
import json
import os
import re
import subprocess
import sys
import sysconfig
import zipfile
from pathlib import Path


def digest(path: Path) -> str:
    value = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            value.update(chunk)
    return value.hexdigest()


def confined(root: Path, relative: str) -> Path:
    path = root / relative
    if not path.is_relative_to(root) or path.resolve() != path:
        raise ValueError(f"Unexpected runtime path: {relative}")
    return path


def normalize(name: str) -> str:
    return re.sub("[-_.]+", "-", name).lower()


def prepare(root: Path, spec: dict, trial: str | None = None) -> tuple:
    """Validate all inputs before creating any directory or starting uv."""
    if not root.is_absolute() or root.resolve() != root or not root.is_dir():
        raise ValueError("An absolute physical runtime root is required")
    if spec["schema"] != "quant.wheel-set/v1":
        raise ValueError("Unsupported manifest")
    profile = spec["profile"]
    if not re.fullmatch(r"(research|production|specialized)/[a-z0-9][a-z0-9-]*", profile):
        raise ValueError("Invalid profile")
    if trial is not None and not re.fullmatch("[a-z0-9][a-z0-9-]*", trial):
        raise ValueError("Invalid experiment name")
    target = confined(root, f"experiments/{trial}" if trial else profile)
    host = (sys.implementation.name, sys.version.split()[0], sysconfig.get_platform())
    if host != (spec["implementation"], spec["python"], spec["platform"]):
        raise ValueError(f"Python implementation, version or platform differs from {host}")
    version = spec["uv"]["version"]
    if not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", version):
        raise ValueError("Invalid tool version")
    binary = "uv.exe" if os.name == "nt" else "uv"
    uv = confined(root, f"tools/uv-{version}/{binary}")
    if digest(uv) != spec["uv"]["sha256"]:
        raise ValueError("uv digest mismatch")
    wheels = []
    expected = {}
    for row in spec["wheels"]:
        name = normalize(row["name"])
        filename, sha = row["file"], row["sha256"]
        if not re.fullmatch("[0-9a-f]{64}", sha) or not re.fullmatch(
            r"[A-Za-z0-9_][A-Za-z0-9_.+-]*\.whl", filename
        ):
            raise ValueError("Invalid wheel reference")
        if name in expected or normalize(filename.split("-")[0]) != name:
            raise ValueError(f"Duplicate or mismatched distribution: {name}")
        path = confined(root, f"cache/wheels/{sha}/{filename}")
        if path.stat().st_size != row["size"] or digest(path) != sha:
            raise ValueError(f"Wheel digest mismatch: {filename}")
        expected[name] = row["version"]
        wheels.append(path)
    if not wheels:
        raise ValueError("Empty wheel set")
    return target, uv, wheels, expected


def check_source(site: Path, wheel: Path) -> None:
    """Distinguish builds that have identical distribution names and versions."""
    with zipfile.ZipFile(wheel) as archive:
        for member in archive.namelist():
            if not member.endswith((".py", ".pyd", ".dll", ".so")):
                continue
            if member.split("/")[0].endswith(".data"):
                continue
            path = confined(site, member)
            if digest(path) != hashlib.sha256(archive.read(member)).hexdigest():
                raise ValueError(f"Installed code differs from {wheel.name}: {member}")


def run(root: Path, manifest: Path, action: str, trial: str | None = None) -> dict:
    raw = manifest.read_bytes()
    spec = json.loads(raw)
    target, uv, wheels, expected = prepare(root, spec, trial)
    if action not in {"plan", "create", "verify"}:
        raise ValueError("Unknown action")
    report = {
        "target": str(target),
        "profile": spec["profile"],
        "packages": len(wheels),
        "manifest_sha256": hashlib.sha256(raw).hexdigest(),
        "action": action,
        "activated": False,
    }
    if action == "plan":
        return report
    cache = confined(root, "cache/uv")
    env = {
        k: v
        for k, v in os.environ.items()
        if not k.upper().startswith(("UV_", "PIP_", "PYTHON", "VIRTUAL_ENV", "CONDA_"))
    }
    # Retain one shared wheel store. Avoid a second persistent copy of the
    # expanded wheels, and keep temporary paths on the runtime volume.
    cache.mkdir(parents=True, exist_ok=True)
    env.update(
        TEMP=str(cache),
        TMP=str(cache),
        TMPDIR=str(cache),
        UV_NO_CACHE="true",
        UV_PYTHON_DOWNLOADS="never",
        UV_OFFLINE="true",
        UV_NO_CONFIG="true",
        UV_LINK_MODE="copy",
    )
    python = confined(target, "Scripts/python.exe") if os.name == "nt" else target / "bin/python"
    if action == "create":
        # Reserve the final address first. Never clear, move or upgrade an existing venv.
        target.mkdir(exist_ok=False)
        subprocess.run([uv, "venv", "--python", sys.executable, target], env=env, check=True)
        subprocess.run(
            [uv, "pip", "install", "--no-index", "--no-deps", "--python", python, *wheels],
            env=env,
            check=True,
        )
    if not python.is_file() or not (target / "pyvenv.cfg").is_file():
        raise ValueError("Interpreter or configuration missing")
    site = confined(
        target,
        "Lib/site-packages"
        if os.name == "nt"
        else f"lib/python{sys.version_info.major}.{sys.version_info.minor}/site-packages",
    )
    actual = sorted(
        (normalize(d.name), d.version) for d in importlib.metadata.distributions(path=[str(site)])
    )
    if actual != sorted(expected.items()):
        raise ValueError("Installed distributions differ from the manifest")
    for wheel, row in zip(wheels, spec["wheels"], strict=True):
        if "source" in row:
            check_source(site, wheel)
    probe = "import sys,sysconfig;print(sys.version.split()[0],sysconfig.get_platform())"
    observed = subprocess.check_output([python, "-I", "-B", "-S", "-c", probe], env=env, text=True)
    if observed.strip() != f"{spec['python']} {spec['platform']}":
        raise ValueError("Target interpreter differs from manifest")
    subprocess.run([uv, "pip", "check", "--python", python], env=env, check=True)
    report["verified"] = True
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["plan", "create", "verify"])
    parser.add_argument("--root", required=True, type=Path)
    parser.add_argument("--manifest", required=True, type=Path)
    parser.add_argument("--trial", help="Use experiments/NAME instead of the profile address")
    args = parser.parse_args()
    print(json.dumps(run(args.root, args.manifest, args.action, args.trial), ensure_ascii=False))


if __name__ == "__main__":
    main()
