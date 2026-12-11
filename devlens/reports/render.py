"""Reports contain structured evidence, never source excerpts."""

import json

from rich.console import Console
from rich.table import Table

from devlens.core.models import Analysis


def escape(value: object) -> str:
    return str(value).replace("|", "\\|").replace("\n", " ").replace("<", "&lt;")


def markdown(report: Analysis) -> str:
    inv = report.inventory
    lines = [
        "# DevLens analysis",
        "",
        f"Files: {len(inv.files)} · "
        f"Dependencies: {len(report.dependencies)} · Findings: {len(report.findings)}",
        "",
        "## Inventory",
        "",
        f"Languages: {escape(inv.languages)}",
        "",
        f"Framework hints: {escape(', '.join(inv.frameworks) or 'None')}",
        "",
        f"Monorepo hint: {inv.monorepo}; skipped entries: {inv.skipped}",
        "",
        "## Findings",
        "",
    ]
    for finding in report.findings:
        lines += [
            f"### {escape(finding.id)}",
            "",
            f"**{finding.severity.upper()}** · {finding.category} · "
            f"Confidence: {finding.confidence}",
            "",
            escape(finding.description),
            "",
            f"Location: {escape(finding.file or 'Project')}:{finding.line or '-'}",
            "",
            f"Evidence: {escape(finding.evidence)}",
            "",
            f"Action: {escape(finding.action)}",
            "",
        ]
    if not report.findings:
        lines += ["No findings from the enabled checks. This is not a security guarantee.", ""]
    lines += [
        "## Dependencies",
        "",
        "| Package | Ecosystem | Requirement | Manifest | Kind |",
        "| --- | --- | --- | --- | --- |",
    ]
    for dep in report.dependencies:
        lines.append(
            f"| {escape(dep.name)} | {dep.ecosystem} | {escape(dep.requirement)} | "
            f"{escape(dep.manifest)} | {'direct' if dep.direct else 'lock/indirect'} |"
        )
    lines += [
        "",
        "## Architecture",
        "",
        f"Modules: {len(report.modules)}; local import edges: {len(report.edges)}",
        "",
    ]
    lines += [f"- {escape(a)} → {escape(b)}" for a, b in report.edges]
    lines += ["", "## Technical debt", ""]
    lines += [f"- **{key}**: {escape(value)}" for key, value in report.debt.items()]
    lines += ["", "## Coverage and limitations", ""]
    lines += [f"- {escape(item)}" for item in [*report.coverage, *inv.warnings]]
    return "\n".join(lines) + "\n"


def graph_json(report: Analysis) -> str:
    return json.dumps(
        {
            "directed": True,
            "nodes": [{"id": m} for m in report.modules],
            "edges": [{"source": a, "target": b} for a, b in report.edges],
        },
        indent=2,
    )


def terminal(report: Analysis, console: Console) -> None:
    console.print("DevLens", style="bold cyan")
    inv = report.inventory
    console.print(
        f"{len(inv.files)} files · {len(inv.languages)} languages · "
        f"{len(report.dependencies)} dependencies · {len(report.findings)} findings"
    )
    table = Table("Severity", "Finding", "Location", "Confidence")
    colors = {
        "critical": "bold red",
        "high": "red",
        "medium": "yellow",
        "low": "blue",
        "info": "cyan",
    }
    for finding in report.findings[:100]:
        table.add_row(
            finding.severity.upper(),
            finding.description,
            f"{finding.file or '-'}:{finding.line or '-'}",
            finding.confidence,
            style=colors[finding.severity],
        )
    console.print(table)
    if len(report.findings) > 100:
        console.print("Showing first 100 findings. Export JSON or Markdown for all findings.")
    console.print(f"Debt points: {report.debt.get('points', 0)} (heuristic)")
    console.print("Languages: " + ", ".join(f"{k} ({v})" for k, v in inv.languages.items()))
    for warning in [*inv.warnings, *report.coverage]:
        console.print("• " + warning, style="dim")
