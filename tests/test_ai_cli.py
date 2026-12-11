import json

from typer.testing import CliRunner

from devlens.ai.providers import summary_prompt
from devlens.cli import app
from devlens.core.engine import run

runner = CliRunner()


def test_ai_minimal_payload(tmp_path):
    (tmp_path / "private-name.py").write_text('password = "abcdefghi"')
    prompt = summary_prompt(run(tmp_path))
    assert "private-name" not in prompt
    assert "abcdefghi" not in prompt
    assert str(tmp_path) not in prompt


def test_commands(tmp_path):
    (tmp_path / "main.py").write_text("import missing\n")
    for command in (
        "scan",
        "analyze",
        "architecture",
        "dependencies",
        "quality",
        "security",
        "report",
    ):
        result = runner.invoke(app, [command, str(tmp_path), "--format", "json", "--no-ai"])
        assert result.exit_code == 0, result.output
        assert json.loads(result.stdout)["inventory"]["files"]
    assert runner.invoke(app, ["version"]).exit_code == 0
    assert runner.invoke(app, ["--help"]).exit_code == 0


def test_cli_errors_and_outputs(tmp_path):
    assert runner.invoke(app, ["scan", str(tmp_path / "missing")]).exit_code == 1
    assert runner.invoke(app, ["scan", str(tmp_path), "--format", "bogus"]).exit_code != 0
    assert runner.invoke(app, ["analyze", str(tmp_path), "--ai"]).exit_code != 0
    output = tmp_path / "out.md"
    result = runner.invoke(app, ["report", str(tmp_path), "--output", str(output)])
    assert result.exit_code == 0, result.output
    assert output.read_text().startswith("# DevLens")
    assert runner.invoke(app, ["report", str(tmp_path), "--output", str(output)]).exit_code == 1
    db = tmp_path / "history.sqlite3"
    result = runner.invoke(
        app, ["analyze", str(tmp_path), "--quiet", "--record", "--database", str(db)]
    )
    assert result.exit_code == 0, result.output
    result = runner.invoke(app, ["history", "--database", str(db), "--format", "json"])
    assert len(json.loads(result.stdout)) == 1


def test_no_ai_overrides_request(tmp_path, monkeypatch):
    def fail(*args, **kwargs):
        raise AssertionError("AI should have been disabled")

    monkeypatch.setattr("devlens.ai.providers.HTTPProvider.explain", fail)
    result = runner.invoke(app, ["analyze", str(tmp_path), "--ai", "--no-ai", "--format", "json"])
    assert result.exit_code == 0, result.output
    assert json.loads(result.stdout)["schema_version"] == "1"


def test_symlink_output_refused(tmp_path):
    target = tmp_path / "original.py"
    target.write_text("keep me")
    link = tmp_path / "report.json"
    link.symlink_to(target)
    result = runner.invoke(app, ["report", str(tmp_path), "--output", str(link)])
    assert result.exit_code == 1
    assert target.read_text() == "keep me"
