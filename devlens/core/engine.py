"""Deterministic orchestration; analysis never imports target modules."""

from pathlib import Path

from devlens.analyzers import debt, quality
from devlens.architecture import javascript, python
from devlens.core.models import Analysis
from devlens.dependencies import inspector
from devlens.scanners.project import scan
from devlens.security import inspector as security


def run(
    root: Path, mode: str = "analyze", exclude: tuple[str, ...] = (), online: bool = False
) -> Analysis:
    report = Analysis(inventory=scan(root, exclude))
    report.coverage = [
        "Inventory: extension-based languages; manifest-based framework hints.",
        "Read-only; symlinks, binary/invalid UTF-8 and oversized files omitted.",
        "No registry freshness checks; outdated versions are not inferred.",
    ]
    if mode in {"analyze", "report", "dependencies"}:
        report.dependencies, warnings = inspector.inspect(report.inventory)
        report.coverage += warnings
        report.coverage.append(
            "Dependencies: direct manifests; npm/Poetry/Cargo lock entries "
            "are inventory, not resolved reachability. pnpm/yarn inventory only."
        )
        if online:
            from devlens.dependencies.audit import audit

            findings, warnings = audit(report.dependencies)
            report.findings += findings
            report.coverage += warnings
        else:
            report.coverage.append("Vulnerabilities NOT checked (offline). Use --audit for OSV.")
    if mode in {"analyze", "report", "architecture"}:
        graph, findings = python.analyze(report.inventory)
        js_graph, js_findings, coverage = javascript.analyze(report.inventory)
        graph.update(js_graph)
        findings += js_findings
        report.coverage.append(coverage)
        report.modules = sorted(graph.nodes)
        report.edges = sorted(graph.edges)
        report.findings += findings
        report.coverage.append(
            "Architecture: Python static local imports only; dynamic imports, "
            "runtime path changes and other languages unsupported."
        )
    if mode in {"analyze", "report", "quality"}:
        report.findings += quality.analyze(report.inventory)
        report.coverage.append(
            "Quality: text size/exact block duplication; Python AST complexity "
            "and unused-import hints. Not a full type or dataflow analysis."
        )
    if mode in {"analyze", "report", "security"}:
        report.findings += security.analyze(report.inventory)
        report.coverage.append(
            "Security: local signature hints, not verified exploits; "
            "only included working-tree files, not git history."
        )
    report.findings.sort(key=lambda f: (f.file or "", f.line or 0, f.id))
    report.debt = debt.estimate(report.findings)
    return report
