"""Inspect registered interpreters without launching them or evaluating .pth files."""

from __future__ import annotations

import ast
import json
import re
from collections import defaultdict
from pathlib import Path

from packaging.utils import canonicalize_name

from quant_workspace.runtime_readiness import digest


def _absolute(value: str) -> Path:
    if not isinstance(value, str) or not Path(value).is_absolute():
        raise ValueError("Registry paths must be absolute")
    return Path(value)


def _pth_paths(file: Path):
    """Recognise literal lines, site.addsitedir and the Studio sys.path prefix."""
    for line in file.read_text(encoding="utf-8-sig", errors="replace").splitlines():
        line = line.rstrip()
        if not line or line.startswith("#"):
            continue
        if not line.startswith(("import ", "import\t")):
            yield file.parent / line
            continue
        try:
            statements = ast.parse(line).body
        except SyntaxError:
            continue
        for stmt in statements:
            values = []
            if isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Call):
                call = stmt.value
                if ast.unparse(call.func) == "site.addsitedir":
                    values = call.args[:1]
            if (
                isinstance(stmt, ast.Assign)
                and isinstance(stmt.value, (ast.List, ast.Tuple))
                and ast.unparse(stmt.targets[0]) == "sys.path[:0]"
            ):
                values = stmt.value.elts
            for value in values:
                if (
                    isinstance(value, ast.Constant)
                    and isinstance(value.value, str)
                    and Path(value.value).is_absolute()
                ):
                    yield Path(value.value)


def _inspect(root: Path) -> dict:
    issues = []
    cfg = root / "pyvenv.cfg"
    fields = {}
    if cfg.is_file():
        for line in cfg.read_text(encoding="utf-8-sig").splitlines():
            key, _, value = line.partition("=")
            fields[key.strip().lower()] = value.strip()
    else:
        issues.append("config_missing")
    version = fields.get("version") or fields.get("version_info")
    if not version:
        issues.append("version_missing")
    home = fields.get("home")
    if not home or not Path(home).is_absolute() or not Path(home).is_dir():
        issues.append("home_missing")
    if fields.get("include-system-site-packages", "").lower() != "false":
        issues.append("system_packages_not_excluded")
    win = root / "Scripts/python.exe"
    posix = root / "bin/python"
    exe = posix if not win.is_file() and posix.is_file() else win
    if not exe.is_file():
        issues.append("interpreter_missing")
    site = root / "Lib/site-packages"
    if exe == posix and version and re.match(r"^\d+\.\d+", version):
        site = root / "lib" / ("python" + ".".join(version.split(".")[:2])) / "site-packages"
    if not site.is_dir():
        issues.append("site_missing")
    packages = []
    for info in sorted(site.glob("*.dist-info")):
        name, sep, value = info.stem.rpartition("-")
        if not sep or not name or not value:
            issues.append("invalid_distribution")
            continue
        packages.append(f"{canonicalize_name(name)}=={value}")
    links = []
    pths = sorted(site.glob("*.pth"))
    for file in pths:
        for path in _pth_paths(file):
            target = path.resolve()
            exists = target.is_dir()
            if not exists:
                issues.append("pth_target_missing")
            links.append({"file": file.name, "path": str(target), "exists": exists})
    return {
        "root": str(root),
        "executable": str(exe),
        "python": version,
        "home": home,
        "site": str(site.resolve()),
        "packages": sorted(packages),
        "pth_files": [f.name for f in pths],
        "links": links,
        "issues": sorted(set(issues)),
        "callers": [],
    }


def inventory(registry: Path) -> dict:
    config = json.loads(registry.read_bytes())
    if not isinstance(config, dict) or config.get("schema") != "quant.runtime-registry/v1":
        raise ValueError("Invalid registry")
    roots = config["environments"]
    callers = config["callers"]
    if not isinstance(roots, list) or not roots or not isinstance(callers, dict):
        raise ValueError("Expected environments and named callers")
    rows = [_inspect(root) for root in sorted({_absolute(p).resolve() for p in roots})]
    by_site = {Path(row["site"]): row for row in rows}
    by_exe = {Path(row["executable"]): row for row in rows}
    for row in rows:
        windowless = Path(row["root"]) / "Scripts/pythonw.exe"
        if windowless.is_file():
            by_exe[windowless] = row
    groups = defaultdict(list)
    for row in rows:
        direct = []
        for link in row["links"]:
            target = Path(link["path"])
            if target in by_site:
                direct.append(by_site[target]["root"])
            elif target.name.lower() == "site-packages" and link["exists"]:
                row["issues"].append("unregistered_site")
        row["providers"] = sorted(set(direct))
        if row["packages"] and row["python"]:
            key = digest(json.dumps([row["python"], row["packages"]]).encode())
            groups[key].append(row["root"])
    by_root = {r["root"]: r for r in rows}
    bindings = []
    for name, value in sorted(callers.items()):
        exe = _absolute(value)
        # Resolve directory aliases but keep a POSIX venv's interpreter symlink.
        env = by_exe.get(exe.parent.resolve() / exe.name)
        pending = [env["root"]] if env else []
        seen = set()
        flags = set() if env else {"unregistered_interpreter"}
        while pending:
            path = pending.pop()
            if path in seen:
                continue
            seen.add(path)
            row = by_root[path]
            row["callers"].append(name)
            flags.update(row["issues"])
            pending.extend(row["providers"])
        bindings.append(
            {"caller": name, "executable": value, "uses": sorted(seen), "issues": sorted(flags)}
        )
    return {
        "schema": "quant.runtime-inventory/v1",
        "environments": rows,
        "bindings": bindings,
        "same_metadata": [v for v in groups.values() if len(v) > 1],
        "status": "review" if any(b["issues"] for b in bindings) else "inspected",
        "executed": False,
    }
