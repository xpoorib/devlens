"""Opt-in OSV queries send only public package coordinates, never source."""

import json
from urllib.error import URLError
from urllib.request import Request, urlopen

from devlens.core.models import Dependency, Finding


def audit(dependencies: list[Dependency]) -> tuple[list[Finding], list[str]]:
    findings: list[Finding] = []
    warnings: list[str] = []
    seen: set[tuple[str, str, str]] = set()
    for dep in dependencies:
        if not dep.version:
            continue
        key = (dep.ecosystem, dep.name, dep.version)
        if key in seen:
            continue
        seen.add(key)
        if len(seen) > 100:
            warnings.append("OSV audit capped at 100 unique pinned packages")
            break
        body = json.dumps(
            {"package": {"name": dep.name, "ecosystem": dep.ecosystem}, "version": dep.version}
        ).encode()
        request = Request(
            "https://api.osv.dev/v1/query",
            data=body,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urlopen(request, timeout=5) as response:  # noqa: S310
                raw = response.read(2_000_001)
            if len(raw) > 2_000_000:
                raise ValueError("Response too large")
            data = json.loads(raw)
            for vuln in data.get("vulns", []):
                identifier = vuln.get("id")
                if not identifier or vuln.get("withdrawn"):
                    continue
                findings.append(
                    Finding(
                        id=f"osv:{identifier}:{dep.name}:{dep.version}",
                        category="security",
                        severity="high",
                        description="OSV reports an affected package version",
                        file=dep.manifest,
                        confidence="high",
                        evidence=f"OSV advisory {identifier}; {dep.ecosystem}/{dep.name} "
                        f"{dep.version}. Severity is DevLens triage, not advisory CVSS.",
                        action=f"Review https://osv.dev/vulnerability/{identifier} and upgrade",
                    )
                )
        except (URLError, OSError, ValueError, TypeError, AttributeError):
            warnings.append("OSV lookup failed; vulnerability status is unknown")
            break
    if not seen:
        warnings.append("No pinned versions available for OSV; vulnerability status is unknown")
    return findings, warnings
