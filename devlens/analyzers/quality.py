"""Transparent size, complexity, duplication and Python unused-import heuristics."""

import ast
import hashlib
from collections import defaultdict
from pathlib import Path

from devlens.core.models import Finding, Inventory
from devlens.scanners.project import safe_text


class Decisions(ast.NodeVisitor):
    """Count decisions within one function, excluding nested scopes."""

    def __init__(self) -> None:
        self.complexity = 1

    def generic_visit(self, node: ast.AST) -> None:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Lambda)):
            return
        if isinstance(
            node,
            (
                ast.If,
                ast.For,
                ast.AsyncFor,
                ast.While,
                ast.IfExp,
                ast.ExceptHandler,
                ast.comprehension,
            ),
        ):
            self.complexity += 1
        if isinstance(node, ast.BoolOp):
            self.complexity += len(node.values) - 1
        if isinstance(node, ast.Match):
            self.complexity += max(0, len(node.cases) - 1)
        super().generic_visit(node)


def analyze(inventory: Inventory) -> list[Finding]:
    findings: list[Finding] = []
    blocks: dict[str, list[tuple[str, int]]] = defaultdict(list)

    def emit(
        rule: str,
        path: str,
        line: int,
        description: str,
        evidence: str,
        action: str,
        severity: str = "medium",
        confidence: str = "medium",
    ) -> None:
        findings.append(
            Finding(
                id=f"{rule}:{path}:{line}",
                category="quality",
                severity=severity,
                description=description,
                file=path,
                line=line,
                evidence=evidence,
                action=action,
                confidence=confidence,
            )
        )

    for file in inventory.files:
        if file.language == "Other":
            continue
        text = safe_text(Path(inventory.root), file.path)
        if text is None:
            continue
        lines = text.splitlines()
        if len(lines) > 500:
            emit(
                "file-size",
                file.path,
                1,
                "Oversized source file",
                f"{len(lines)} lines; threshold: 500",
                "Split cohesive responsibilities",
            )
        normalized = [
            (i + 1, line.strip())
            for i, line in enumerate(lines)
            if line.strip() and not line.lstrip().startswith(("#", "//"))
        ]
        # Non-overlapping blocks keep memory linear and avoid redundant sliding-window reports.
        for offset in range(0, len(normalized) - 11, 12):
            block = "\n".join(line for _, line in normalized[offset : offset + 12])
            if len(block) >= 160:
                digest = hashlib.sha256((file.language + block).encode()).hexdigest()
                blocks[digest].append((file.path, normalized[offset][0]))
        if file.language != "Python":
            continue
        try:
            tree = ast.parse(text)
        except (SyntaxError, RecursionError):
            continue
        for node in ast.walk(tree):
            if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            length = (node.end_lineno or node.lineno) - node.lineno + 1
            if length > 60:
                emit(
                    "function-size",
                    file.path,
                    node.lineno,
                    "Oversized Python function",
                    f"{length} lines; threshold: 60",
                    "Extract focused helper functions",
                )
            visitor = Decisions()
            for statement in node.body:
                visitor.visit(statement)
            if visitor.complexity > 10:
                emit(
                    "complexity",
                    file.path,
                    node.lineno,
                    "Complex Python function",
                    f"Decision complexity: {visitor.complexity}; threshold: 10",
                    "Reduce branching and add focused tests",
                )
        # Conservative module-level heuristic; skip re-export modules and dynamic namespaces.
        used = {
            node.id
            for node in ast.walk(tree)
            if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load)
        }
        dynamic = any(
            isinstance(n, ast.Call)
            and isinstance(n.func, ast.Name)
            and n.func.id in {"exec", "eval", "globals", "locals"}
            for n in ast.walk(tree)
        )
        exported = {
            n.value
            for n in ast.walk(tree)
            if isinstance(n, ast.Constant) and isinstance(n.value, str)
        }
        if not file.path.endswith("__init__.py") and not dynamic:
            for node in tree.body:
                if not isinstance(node, (ast.Import, ast.ImportFrom)):
                    continue
                if isinstance(node, ast.ImportFrom) and node.module == "__future__":
                    continue
                for alias in node.names:
                    name = alias.asname or alias.name.split(".")[0]
                    if name not in used | exported and name != "*" and alias.asname != alias.name:
                        emit(
                            "unused-import",
                            file.path,
                            node.lineno,
                            "Possibly unused module-level Python import",
                            "Imported binding has no static name load in this file",
                            "Verify side effects and re-exports before removing",
                            "low",
                            "low",
                        )
    for locations in blocks.values():
        if len(locations) > 1:
            path, line = locations[0]
            emit(
                "duplication",
                path,
                line,
                "Repeated normalized 12-line block",
                f"{len(locations)} occurrences; locations: "
                + ", ".join(f"{p}:{n}" for p, n in locations[:10]),
                "Review whether a shared abstraction improves clarity",
            )
    return findings
