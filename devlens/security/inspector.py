"""Local security indicators. Matched source and credential values never leave this module."""

import re
from pathlib import Path

from devlens.core.models import Finding, Inventory
from devlens.scanners.project import safe_text

RULES = {
    "private-key": (
        re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----"),
        "Private key material",
        "high",
        "high",
    ),
    "aws-access-key": (
        re.compile(r"\b(?:AKIA|ASIA)[A-Z0-9]{16}\b"),
        "Possible AWS access identifier",
        "high",
        "medium",
    ),
    "github-token": (
        re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,})\b"),
        "Possible GitHub credential",
        "high",
        "high",
    ),
    "credential-assignment": (
        re.compile(
            r"""(?i)\b(?:password|api_key|secret_key|access_token)\s*[:=]\s*["'][^"'\n]{8,}["']"""
        ),
        "Possible hardcoded credential",
        "medium",
        "low",
    ),
}


def analyze(inventory: Inventory) -> list[Finding]:
    findings: list[Finding] = []
    for file in inventory.files:
        text = safe_text(Path(inventory.root), file.path)
        if text is None:
            continue
        for number, line in enumerate(text.splitlines(), 1):
            for rule, (pattern, description, severity, confidence) in RULES.items():
                if pattern.search(line):
                    findings.append(
                        Finding(
                            id=f"{rule}:{file.path}:{number}",
                            category="security",
                            severity=severity,
                            description=description,
                            file=file.path,
                            line=number,
                            evidence=f"Matched {rule} signature; value redacted",
                            confidence=confidence,
                            action="Verify locally; if real, revoke/rotate and remove from history",
                        )
                    )
            if file.language == "Python" and re.search(r"\bDEBUG\s*=\s*True\b", line):
                findings.append(
                    Finding(
                        id=f"debug:{file.path}:{number}",
                        category="security",
                        severity="low",
                        description="Debug mode enabled in Python configuration",
                        file=file.path,
                        line=number,
                        evidence="Literal DEBUG=True setting; deployment context unknown",
                        confidence="low",
                        action="Ensure debug mode is disabled in production",
                    )
                )
    return findings
