"""Bounded, symlink-safe scanner with per-directory gitignore rules."""

import os
from pathlib import Path

from pathspec import GitIgnoreSpec

from devlens.core.models import FileEntry, Inventory

LANGUAGES = {
    ".py": "Python",
    ".js": "JavaScript",
    ".jsx": "JavaScript",
    ".ts": "TypeScript",
    ".tsx": "TypeScript",
    ".rs": "Rust",
    ".go": "Go",
    ".java": "Java",
    ".c": "C",
    ".h": "C",
    ".cpp": "C++",
    ".rb": "Ruby",
    ".sh": "Shell",
    ".html": "HTML",
    ".css": "CSS",
    ".sql": "SQL",
}
MANIFESTS = {
    "pyproject.toml",
    "requirements.txt",
    "Pipfile",
    "poetry.lock",
    "package.json",
    "package-lock.json",
    "pnpm-lock.yaml",
    "yarn.lock",
    "Cargo.toml",
    "Cargo.lock",
    "go.mod",
    "go.sum",
}
EXCLUDED = {
    ".git",
    "node_modules",
    ".venv",
    "venv",
    "__pycache__",
    "dist",
    "build",
    "target",
    ".next",
    ".cache",
    ".tox",
    ".pytest_cache",
    ".ruff_cache",
}


def safe_text(root: Path, relative: str, max_bytes: int = 1_000_000) -> str | None:
    """Refuse symlinks, binary files, oversized files and paths outside root."""
    path = root / relative
    try:
        if any(p.is_symlink() for p in [path, *path.parents]):
            return None
        path.resolve().relative_to(root.resolve())
        with path.open("rb") as stream:
            data = stream.read(max_bytes + 1)
        if len(data) > max_bytes or b"\x00" in data:
            return None
        return data.decode("utf-8")
    except (OSError, ValueError, UnicodeError):
        return None


def scan(
    root: Path, exclude: tuple[str, ...] = (), max_files: int = 50_000, max_bytes: int = 1_000_000
) -> Inventory:
    root = root.expanduser().resolve()
    if not root.is_dir():
        raise ValueError(f"Not a directory: {root}")
    result = Inventory(root=str(root))
    custom = GitIgnoreSpec.from_lines(exclude)

    def walk(directory: Path, rules: list[tuple[Path, GitIgnoreSpec]]) -> None:
        content = safe_text(root, str((directory / ".gitignore").relative_to(root)))
        if content is not None:
            rules = [*rules, (directory, GitIgnoreSpec.from_lines(content.splitlines()))]
        try:
            with os.scandir(directory) as entries:
                children = sorted(entries, key=lambda e: e.name)
        except OSError:
            result.warnings.append("An unreadable directory was skipped")
            return
        for entry in children:
            if len(result.files) >= max_files:
                if "File limit reached" not in result.warnings:
                    result.warnings.append("File limit reached")
                return
            path = Path(entry.path)
            try:
                is_dir = entry.is_dir(follow_symlinks=False)
                rel = path.relative_to(root).as_posix() + ("/" if is_dir else "")
                ignored = False
                for base, spec in rules:
                    match = spec.check_file(
                        path.relative_to(base).as_posix() + ("/" if is_dir else "")
                    )
                    if match.include is not None:
                        ignored = match.include
                if (
                    entry.is_symlink()
                    or entry.name in EXCLUDED
                    or ignored
                    or custom.match_file(rel)
                ):
                    result.skipped += 1
                    continue
                if is_dir:
                    walk(path, rules)
                elif entry.is_file(follow_symlinks=False):
                    size = entry.stat(follow_symlinks=False).st_size
                    if size > max_bytes:
                        result.skipped += 1
                        continue
                    language = LANGUAGES.get(path.suffix.lower(), "Other")
                    result.files.append(FileEntry(path=rel, language=language, size=size))
                    if language != "Other":
                        result.languages[language] = result.languages.get(language, 0) + 1
                    if entry.name in MANIFESTS:
                        result.manifests.append(rel)
                    if entry.name.startswith(".") or entry.name.endswith(
                        (".toml", ".yaml", ".yml", ".json")
                    ):
                        result.configs.append(rel)
            except OSError:
                result.skipped += 1

    walk(root, [])
    result.monorepo = (
        len(
            {
                str(Path(p).parent)
                for p in result.manifests
                if Path(p).name in {"package.json", "pyproject.toml", "Cargo.toml"}
            }
        )
        > 1
    )
    # Manifest-based detection only; never import a project's dependencies.
    markers = {
        "django": "Django",
        "fastapi": "FastAPI",
        '"react"': "React",
        '"next"': "Next.js",
        '"vue"': "Vue",
        "[workspace]": "Cargo workspace",
        '"workspaces"': "npm workspaces",
    }
    for manifest in result.manifests:
        text = (safe_text(root, manifest) or "").lower()
        for marker, name in markers.items():
            if marker in text and name not in result.frameworks:
                result.frameworks.append(name)
        if '"workspaces"' in text or "[workspace]" in text:
            result.monorepo = True
    return result
