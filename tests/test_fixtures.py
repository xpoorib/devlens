from pathlib import Path

from devlens.core.engine import run


def test_polyglot_fixture():
    report = run(Path(__file__).parent / "fixtures/polyglot")
    assert report.inventory.monorepo
    assert "React" in report.inventory.frameworks
    assert {"Python", "JavaScript"} <= report.inventory.languages.keys()
    assert ("app", "helper") in report.edges
    assert {d.name for d in report.dependencies} == {"httpx", "react"}
