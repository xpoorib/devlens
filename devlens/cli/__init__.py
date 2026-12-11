"""Professional CLI. Network and persistent writes require explicit options."""

import json
import os
import sqlite3
from contextlib import nullcontext as _null_status
from pathlib import Path
from typing import Annotated

import typer
from rich.console import Console
from rich.table import Table

from devlens import __version__
from devlens.core.engine import run
from devlens.reports.render import graph_json, markdown, terminal
from devlens.storage.history import list_runs, save

app = typer.Typer(no_args_is_help=True, help="DevLens — local-first repository intelligence.")
console = Console(stderr=True, markup=False, highlight=False)
DEFAULT_DB = Path.home() / ".devlens" / "history.sqlite3"


def analyze_command(
    ctx: typer.Context,
    path: Annotated[Path, typer.Argument(help="Repository directory; never executed.")] = Path("."),
    format: Annotated[
        str, typer.Option("--format", "-f", help="terminal, json, markdown, graph")
    ] = "terminal",
    output: Annotated[
        Path | None, typer.Option("--output", "-o", help="Create a report file.")
    ] = None,
    exclude: Annotated[
        list[str] | None, typer.Option(help="Repeatable gitignore patterns.")
    ] = None,
    no_ai: Annotated[
        bool, typer.Option("--no-ai", help="Disable optional AI explanation.")
    ] = False,
    verbose: Annotated[bool, typer.Option("--verbose", "-v")] = False,
    quiet: Annotated[
        bool, typer.Option("--quiet", "-q", help="Suppress terminal chatter.")
    ] = False,
    audit: Annotated[
        bool, typer.Option(help="Consent to send pinned package names/versions to OSV.")
    ] = False,
    record: Annotated[bool, typer.Option(help="Save a summary to local SQLite history.")] = False,
    database: Annotated[Path, typer.Option(help="History database path.")] = DEFAULT_DB,
    ai: Annotated[bool, typer.Option(help="Request an optional AI advisory summary.")] = False,
    consent_ai: Annotated[
        bool, typer.Option(help="Consent to send aggregate counts to AI.")
    ] = False,
) -> None:
    """Analyze without executing project code. Offline and read-only by default."""
    if format not in {"terminal", "json", "markdown", "graph"}:
        raise typer.BadParameter("--format must be terminal, json, markdown or graph")
    if ai and not no_ai and not consent_ai:
        raise typer.BadParameter("AI requires --consent-ai; only aggregate counts are sent")
    mode = ctx.info_name or "analyze"
    if audit and mode not in {"analyze", "report", "dependencies"}:
        raise typer.BadParameter("--audit is supported by analyze, report and dependencies")
    try:
        if verbose and not quiet:
            console.print(f"Running {mode}: bounded read-only scan; network audit={audit}")
        # Spinner is confined to interactive stderr; JSON stdout stays machine-readable.
        with (
            console.status("Analyzing repository…", spinner="dots")
            if (console.is_terminal and not quiet)
            else _null_status()
        ):
            report = run(path, mode, tuple(exclude or ()), online=audit)
        if ai and not no_ai:
            from devlens.ai.providers import HTTPProvider

            endpoint = os.environ.get("DEVLENS_AI_ENDPOINT", "http://localhost:11434")
            kind = os.environ.get("DEVLENS_AI_PROVIDER", "ollama")
            if kind not in {"ollama", "openai"}:
                raise ValueError("DEVLENS_AI_PROVIDER must be ollama or openai")
            model = os.environ.get("DEVLENS_AI_MODEL", "")
            if not model:
                raise ValueError("Set DEVLENS_AI_MODEL before requesting AI")
            provider = HTTPProvider(endpoint, model, os.environ.get("DEVLENS_AI_KEY", ""), kind)
            try:
                advisory = provider.explain(report)
                # Kept separate from deterministic findings, never treated as evidence.
                report.coverage.append("AI advisory (unverified): " + advisory)
            except Exception:
                report.coverage.append("AI unavailable; deterministic results are unchanged.")
        rendered: str | None = None
        if format == "json":
            rendered = report.model_dump_json(indent=2)
        elif format == "markdown":
            rendered = markdown(report)
        elif format == "graph":
            rendered = graph_json(report)
        if output:
            if output.is_symlink():
                raise ValueError("Refusing to write through an output symlink")
            # Exclusive creation prevents accidental source/report overwrites.
            with output.open("x", encoding="utf-8") as stream:
                stream.write(rendered if rendered is not None else markdown(report))
            if not quiet:
                console.print(f"Report written: {output}")
        elif rendered is not None:
            typer.echo(rendered)
        elif not quiet:
            terminal(report, console)
        if record:
            save(database, report)
    except (OSError, ValueError, RecursionError, sqlite3.Error) as exc:
        if isinstance(exc, sqlite3.Error):
            message = "Unable to write local history database"
        elif isinstance(exc, RecursionError):
            message = "Repository nesting or syntax exceeds safe recursion limits"
        elif isinstance(exc, FileExistsError):
            message = "Output file already exists; choose a new path"
        else:
            message = str(exc)
        console.print(f"Error: {message}", style="red")
        raise typer.Exit(1) from None


for _name in ("scan", "analyze", "architecture", "dependencies", "quality", "security", "report"):
    app.command(
        _name,
        help={
            "scan": "Inventory languages, frameworks and project files.",
            "architecture": "Analyze Python local imports, cycles and coupling.",
            "dependencies": "Inspect supported manifests and lockfiles offline.",
            "quality": "Inspect duplication, sizes and Python maintainability.",
            "security": "Find local security indicators with redacted evidence.",
            "report": "Generate a complete repository analysis report.",
            "analyze": "Run all deterministic analyzers.",
        }[_name],
    )(analyze_command)


@app.command()
def version() -> None:
    """Print the installed version."""
    typer.echo(__version__)


@app.command()
def history(
    database: Annotated[Path, typer.Option()] = DEFAULT_DB,
    format: Annotated[str, typer.Option("--format", "-f")] = "terminal",
    limit: Annotated[int, typer.Option(min=1, max=1000)] = 20,
) -> None:
    """List opt-in local analysis summaries (no source stored)."""
    if format not in {"terminal", "json"}:
        raise typer.BadParameter("History supports terminal or json")
    try:
        rows = list_runs(database, limit)
    except Exception:
        console.print("Error: Unable to read history database", style="red")
        raise typer.Exit(1) from None
    if format == "json":
        typer.echo(json.dumps(rows, indent=2))
    else:
        table = Table("ID", "UTC", "Repository", "Files", "Findings", "Debt")
        for row in rows:
            table.add_row(
                *(str(row[key]) for key in ("id", "created", "root", "files", "findings", "debt"))
            )
        Console(markup=False, highlight=False).print(table)
