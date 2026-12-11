"""Opt-in SQLite history stores summaries, not source, credentials or report bodies."""

import sqlite3
from datetime import UTC, datetime
from pathlib import Path

from devlens.core.models import Analysis


def connect(path: Path) -> sqlite3.Connection:
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(path, timeout=5)
    connection.execute(
        "CREATE TABLE IF NOT EXISTS runs "
        "(id INTEGER PRIMARY KEY, created TEXT, root TEXT, files INTEGER, "
        "findings INTEGER, debt INTEGER)"
    )
    return connection


def save(path: Path, report: Analysis) -> None:
    with connect(path) as db:
        db.execute(
            "INSERT INTO runs(created,root,files,findings,debt) VALUES(?,?,?,?,?)",
            (
                datetime.now(UTC).isoformat(),
                report.inventory.root,
                len(report.inventory.files),
                len(report.findings),
                report.debt["points"],
            ),
        )


def list_runs(path: Path, limit: int = 20) -> list[dict]:
    if not path.exists():
        return []
    with connect(path) as db:
        db.row_factory = sqlite3.Row
        return [
            dict(row) for row in db.execute("SELECT * FROM runs ORDER BY id DESC LIMIT ?", (limit,))
        ]
