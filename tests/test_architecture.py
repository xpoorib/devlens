from devlens.architecture.python import analyze
from devlens.scanners.project import scan


def test_cycle(tmp_path):
    (tmp_path / "a.py").write_text("import b")
    (tmp_path / "b.py").write_text("import a")
    graph, findings = analyze(scan(tmp_path))
    assert set(graph.edges) == {("a", "b"), ("b", "a")}
    assert len(findings) == 1
    assert findings[0].id.startswith("cycle:")


def test_relative_src_layout(tmp_path):
    (tmp_path / "src/pkg").mkdir(parents=True)
    (tmp_path / "src/pkg/__init__.py").write_text("")
    (tmp_path / "src/pkg/a.py").write_text("from . import b")
    (tmp_path / "src/pkg/b.py").write_text("")
    graph, _ = analyze(scan(tmp_path))
    assert ("pkg.a", "pkg.b") in graph.edges


def test_package_initializer_no_self_cycle(tmp_path):
    (tmp_path / "pkg").mkdir()
    (tmp_path / "pkg/__init__.py").write_text("from . import b")
    (tmp_path / "pkg/b.py").write_text("")
    graph, findings = analyze(scan(tmp_path))
    assert ("pkg", "pkg") not in graph.edges
    assert not findings


def test_javascript_graph(tmp_path):
    import pytest

    pytest.importorskip("tree_sitter_javascript")
    from devlens.architecture.javascript import analyze as js_analyze

    (tmp_path / "a.js").write_text('import {b} from "./b.js";')
    (tmp_path / "b.js").write_text('export {a} from "./a.js";')
    graph, findings, _ = js_analyze(scan(tmp_path))
    assert len(graph.edges) == 2
    assert findings[0].id.startswith("js-cycle:")
