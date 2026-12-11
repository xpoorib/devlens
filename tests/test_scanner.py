import pytest

from devlens.scanners.project import safe_text, scan


def test_scanning(tmp_path):
    (tmp_path / ".gitignore").write_text("ignored/\n*.log\n!keep.log\n")
    (tmp_path / "main.py").write_text("print(1)")
    (tmp_path / "ignored").mkdir()
    (tmp_path / "ignored/x.py").write_text("")
    (tmp_path / "keep.log").write_text("")
    (tmp_path / "drop.log").write_text("")
    result = scan(tmp_path)
    assert result.languages == {"Python": 1}
    assert "keep.log" in [f.path for f in result.files]
    assert "ignored/x.py" not in [f.path for f in result.files]
    assert "drop.log" not in [f.path for f in result.files]


def test_boundaries(tmp_path):
    (tmp_path / "loop").symlink_to(tmp_path, target_is_directory=True)
    (tmp_path / "large.py").write_text("x" * 100)
    assert scan(tmp_path, max_bytes=10).files == []
    assert safe_text(tmp_path, "../outside") is None
    assert safe_text(tmp_path, "loop/large.py") is None
    with pytest.raises(ValueError):
        scan(tmp_path / "missing")


def test_nested_ignore(tmp_path):
    (tmp_path / ".gitignore").write_text("*.py\n")
    (tmp_path / "src").mkdir()
    (tmp_path / "src/.gitignore").write_text("!ok.py\n")
    (tmp_path / "src/ok.py").write_text("")
    assert scan(tmp_path).languages == {"Python": 1}


def test_caps_exclusions_and_binary(tmp_path):
    (tmp_path / "a.py").write_text("print(1)")
    (tmp_path / "b.py").write_bytes(b"\x00\xff")
    report = scan(tmp_path, max_files=1)
    assert len(report.files) == 1
    assert "File limit reached" in report.warnings
    assert safe_text(tmp_path, "b.py") is None
    assert not scan(tmp_path, exclude=("*.py",)).files
