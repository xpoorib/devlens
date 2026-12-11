"""Offline manifest and lockfile parsing. No resolver or project code is executed."""

import json
import re
import tomllib
from pathlib import Path

from devlens.core.models import Dependency, Inventory
from devlens.scanners.project import safe_text


def inspect(inventory: Inventory) -> tuple[list[Dependency], list[str]]:
    dependencies: list[Dependency] = []
    warnings: list[str] = []
    root = Path(inventory.root)
    for manifest in inventory.manifests:
        text = safe_text(root, manifest)
        if text is None:
            continue
        name = Path(manifest).name

        def add(
            package: str,
            requirement: str,
            ecosystem: str,
            direct: bool = True,
            version: str | None = None,
            source: str = manifest,
        ) -> None:
            # Source URLs may contain credentials, signed queries or embedded tokens.
            if re.search(r"(?:https?|git|ssh|file)://|git@", requirement):
                requirement = "[source URL redacted]"
                version = None
            dependencies.append(
                Dependency(
                    name=package,
                    requirement=requirement,
                    ecosystem=ecosystem,
                    manifest=source,
                    direct=direct,
                    version=version,
                )
            )

        def python_requirement(value: str) -> None:
            match = re.match(r"^\s*([A-Za-z0-9_.-]+)(?:\[[^]]*\])?\s*(.*)$", value)
            if match:
                requirement = match[2].strip() or "*"
                pin = re.fullmatch(r"==([\w.+-]+)", requirement)
                add(match[1], requirement, "PyPI", version=pin[1] if pin else None)

        try:
            if name == "requirements.txt":
                for line in text.splitlines():
                    line = line.split(" #", 1)[0].strip()
                    if line and not line.startswith(("#", "-")):
                        python_requirement(line)
            elif name == "pyproject.toml":
                data = tomllib.loads(text)
                for requirement in data.get("project", {}).get("dependencies", []):
                    python_requirement(requirement)
                for group in data.get("project", {}).get("optional-dependencies", {}).values():
                    for requirement in group:
                        python_requirement(requirement)
                poetry = data.get("tool", {}).get("poetry", {})
                groups = [poetry.get("dependencies", {})]
                groups += [g.get("dependencies", {}) for g in poetry.get("group", {}).values()]
                for group in groups:
                    for package, value in group.items():
                        if package != "python":
                            add(
                                package,
                                value if isinstance(value, str) else str(value.get("version", "*")),
                                "PyPI",
                            )
            elif name in {"Cargo.toml", "poetry.lock", "Cargo.lock"}:
                data = tomllib.loads(text)
                if name.endswith(".lock"):
                    for package in data.get("package", []):
                        add(
                            package["name"],
                            package["version"],
                            "crates.io" if name == "Cargo.lock" else "PyPI",
                            False,
                            package["version"],
                        )
                else:
                    for group in ("dependencies", "dev-dependencies", "build-dependencies"):
                        for package, value in data.get(group, {}).items():
                            add(
                                package,
                                value if isinstance(value, str) else value.get("version", "*"),
                                "crates.io",
                            )
            elif name == "package.json":
                data = json.loads(text)
                for group in (
                    "dependencies",
                    "devDependencies",
                    "optionalDependencies",
                    "peerDependencies",
                ):
                    for package, value in data.get(group, {}).items():
                        pin = value if re.fullmatch(r"\d+\.\d+\.\d+(?:-[\w.-]+)?", value) else None
                        add(package, value, "npm", version=pin)
            elif name == "package-lock.json":
                data = json.loads(text)
                if "packages" in data:
                    for location, package in data["packages"].items():
                        if location and "node_modules/" in location and "version" in package:
                            add(
                                package.get("name", location.rsplit("node_modules/", 1)[-1]),
                                package["version"],
                                "npm",
                                False,
                                package["version"],
                            )
                else:

                    def visit(items: dict) -> None:
                        for package, value in items.items():
                            if "version" in value:
                                add(package, value["version"], "npm", False, value["version"])
                            visit(value.get("dependencies", {}))

                    visit(data.get("dependencies", {}))
            elif name == "go.mod":
                block = False
                for line in text.splitlines():
                    line = line.strip()
                    if line == "require (":
                        block = True
                        continue
                    if line == ")":
                        block = False
                    match = re.match(r"(?:require\s+)?([\w./~-]+)\s+(v[^\s]+)", line)
                    if match and (block or line.startswith("require ")):
                        add(match[1], match[2], "Go", "// indirect" not in line, match[2])
            else:
                warnings.append(f"Inventory only; parsing not supported: {manifest}")
        except (ValueError, KeyError, TypeError, AttributeError, RecursionError):
            warnings.append(f"Could not parse dependency manifest: {manifest}")
    return dependencies, warnings
