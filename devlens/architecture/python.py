"""Python AST import graph: local static imports only, never executes code."""

import ast
from pathlib import Path

import networkx as nx

from devlens.core.models import Finding, Inventory
from devlens.scanners.project import safe_text


def module_name(path: str) -> str:
    parts = list(Path(path).with_suffix("").parts)
    if parts[0] == "src":
        parts.pop(0)
    if parts and parts[-1] == "__init__":
        parts.pop()
    return ".".join(parts)


def analyze(inventory: Inventory) -> tuple[nx.DiGraph, list[Finding]]:
    graph = nx.DiGraph()
    findings: list[Finding] = []
    modules = {module_name(f.path): f.path for f in inventory.files if f.language == "Python"}
    graph.add_nodes_from(modules)
    for module, path in modules.items():
        text = safe_text(Path(inventory.root), path)
        if text is None:
            continue
        try:
            tree = ast.parse(text)
        except (SyntaxError, RecursionError):
            findings.append(
                Finding(
                    id=f"parse:{path}",
                    category="architecture",
                    severity="info",
                    description="Python file could not be parsed",
                    file=path,
                    evidence="AST parsing failed; imports omitted",
                    confidence="high",
                    action="Check syntax or interpreter compatibility",
                )
            )
            continue
        for node in ast.walk(tree):
            candidates: list[str] = []
            if isinstance(node, ast.Import):
                candidates = [alias.name for alias in node.names]
            elif isinstance(node, ast.ImportFrom):
                base = node.module or ""
                if node.level:
                    package = (
                        module.split(".")
                        if path.endswith("__init__.py")
                        else (module.split(".")[:-1])
                    )
                    if node.level > len(package):
                        continue
                    base = ".".join(
                        package[: len(package) - node.level + 1] + ([base] if base else [])
                    )
                candidates = [base, *[f"{base}.{a.name}" for a in node.names]]
            for candidate in candidates:
                while candidate:
                    if candidate in modules:
                        if candidate != module or isinstance(node, ast.Import):
                            graph.add_edge(module, candidate)
                        break
                    candidate = candidate.rpartition(".")[0]
    # SCCs bound output even when a graph contains exponentially many simple cycles.
    for component in nx.strongly_connected_components(graph):
        if len(component) > 1 or any(graph.has_edge(m, m) for m in component):
            members = sorted(component)
            findings.append(
                Finding(
                    id=f"cycle:{members[0]}",
                    category="architecture",
                    severity="medium",
                    description="Circular Python import group",
                    file=modules[members[0]],
                    evidence=f"Strongly connected modules: {', '.join(members[:20])}",
                    confidence="high",
                    action="Extract shared contracts or invert dependencies",
                )
            )
    for module, degree in graph.degree():
        if degree >= 10:
            findings.append(
                Finding(
                    id=f"coupling:{module}",
                    category="architecture",
                    severity="medium",
                    description="Highly coupled module",
                    file=modules[module],
                    evidence=f"Total local import degree: {degree}; threshold: 10",
                    confidence="medium",
                    action="Separate responsibilities and reduce coupling",
                )
            )
    return graph, findings
