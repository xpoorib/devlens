"""Stable report contracts. Evidence must never include raw source or secret values."""

from typing import Literal

from pydantic import BaseModel, Field


class Finding(BaseModel):
    id: str
    category: str
    severity: Literal["info", "low", "medium", "high", "critical"]
    description: str
    file: str | None = None
    line: int | None = None
    evidence: str
    confidence: Literal["low", "medium", "high"] = "medium"
    action: str


class FileEntry(BaseModel):
    path: str
    language: str
    size: int


class Inventory(BaseModel):
    root: str
    files: list[FileEntry] = Field(default_factory=list)
    languages: dict[str, int] = Field(default_factory=dict)
    frameworks: list[str] = Field(default_factory=list)
    manifests: list[str] = Field(default_factory=list)
    configs: list[str] = Field(default_factory=list)
    monorepo: bool = False
    skipped: int = 0
    warnings: list[str] = Field(default_factory=list)


class Dependency(BaseModel):
    name: str
    requirement: str
    ecosystem: str
    manifest: str
    direct: bool = True
    version: str | None = None


class Analysis(BaseModel):
    schema_version: str = "1"
    inventory: Inventory
    findings: list[Finding] = Field(default_factory=list)
    dependencies: list[Dependency] = Field(default_factory=list)
    edges: list[tuple[str, str]] = Field(default_factory=list)
    modules: list[str] = Field(default_factory=list)
    debt: dict[str, int | str] = Field(default_factory=dict)
    coverage: list[str] = Field(default_factory=list)
