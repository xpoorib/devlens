from devlens.analyzers.debt import estimate
from devlens.analyzers.quality import analyze
from devlens.scanners.project import scan


def test_quality(tmp_path):
    (tmp_path / "bad.py").write_text("import os\ndef f(x):\n" + "    if x: x -= 1\n" * 65)
    findings = analyze(scan(tmp_path))
    assert {"unused-import", "function-size", "complexity"} <= {
        f.id.split(":")[0] for f in findings
    }
    assert estimate(findings)["points"] > 0


def test_duplicate(tmp_path):
    text = "\n".join(f"const value{i} = {i};" for i in range(24))
    (tmp_path / "a.js").write_text(text)
    (tmp_path / "b.js").write_text(text)
    assert any(f.id.startswith("duplication") for f in analyze(scan(tmp_path)))


def test_nested_complexity(tmp_path):
    (tmp_path / "a.py").write_text(
        "def outer():\n    def inner(x):\n" + "        if x: pass\n" * 11
    )
    findings = analyze(scan(tmp_path))
    assert [f.line for f in findings if f.id.startswith("complexity")] == [2]
