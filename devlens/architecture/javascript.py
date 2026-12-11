"""Optional Tree-sitter JavaScript static relative-import graph."""

import posixpath
from pathlib import Path

import networkx as nx

from devlens.core.models import Finding, Inventory
from devlens.scanners.project import safe_text


def analyze(inventory: Inventory) -> tuple[nx.DiGraph, list[Finding], str]:
    graph = nx.DiGraph()
    findings: list[Finding] = []
    try:
        import tree_sitter_javascript
        from tree_sitter import Language, Parser
    except ImportError:
        return graph, findings, "JavaScript graph disabled; install devlens[parsing] to enable."
    parser = Parser(Language(tree_sitter_javascript.language()))
    files = {f.path for f in inventory.files if f.language == "JavaScript"}
    graph.add_nodes_from("js:" + path for path in sorted(files))
    for path in sorted(files):
        text = safe_text(Path(inventory.root), path)
        if text is None:
            continue
        source = text.encode()
        tree = parser.parse(source)
        if tree.root_node.has_error:
            findings.append(
                Finding(
                    id=f"js-parse:{path}",
                    category="architecture",
                    severity="info",
                    file=path,
                    description="JavaScript parse contains errors; imports may be incomplete",
                    evidence="Tree-sitter reported syntax errors",
                    confidence="high",
                    action="Check syntax or parser compatibility",
                )
            )
        # Static import/re-export declarations are top-level constructs.
        for node in tree.root_node.named_children:
            if node.type not in {"import_statement", "export_statement"}:
                continue
            target = node.child_by_field_name("source")
            if target is None:
                continue
            literal = source[target.start_byte : target.end_byte].decode()[1:-1]
            if not literal.startswith(".") or "\\" in literal:
                continue
            base = posixpath.normpath(posixpath.join(posixpath.dirname(path), literal))
            candidates = [
                base,
                base + ".js",
                base + ".jsx",
                base + "/index.js",
                base + "/index.jsx",
            ]
            for candidate in candidates:
                if candidate in files:
                    graph.add_edge("js:" + path, "js:" + candidate)
                    break
    for group in nx.strongly_connected_components(graph):
        if len(group) > 1 or any(graph.has_edge(n, n) for n in group):
            members = sorted(group)
            findings.append(
                Finding(
                    id="js-cycle:" + members[0],
                    category="architecture",
                    severity="medium",
                    file=members[0][3:],
                    description="Circular JavaScript import group",
                    evidence="Static relative imports form a strongly connected component",
                    confidence="high",
                    action="Review module initialization order and shared contracts",
                )
            )
    return (
        graph,
        findings,
        (
            "JavaScript graph: Tree-sitter static relative imports/re-exports only; "
            "no TypeScript, require(), aliases or dynamic resolution."
        ),
    )
