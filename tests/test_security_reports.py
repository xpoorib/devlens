import json

from devlens.core.engine import run
from devlens.reports.render import graph_json, markdown
from devlens.storage.history import list_runs, save


def test_redaction_and_reports(tmp_path):
    secret = "ghp_" + "A" * 36
    (tmp_path / "settings.py").write_text('TOKEN = "' + secret + '"\nDEBUG = True\n')
    report = run(tmp_path)
    assert any(f.id.startswith("github-token") for f in report.findings)
    assert secret not in report.model_dump_json()
    assert secret not in markdown(report)
    assert json.loads(graph_json(report))["nodes"]
    db = tmp_path / "history.sqlite3"
    save(db, report)
    assert list_runs(db)[0]["findings"] == len(report.findings)
    assert secret.encode() not in db.read_bytes()


def test_no_execution(tmp_path):
    (tmp_path / "evil.py").write_text('raise RuntimeError("do not execute")')
    assert len(run(tmp_path).inventory.files) == 1
