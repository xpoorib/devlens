"""Debt is an explainable triage heuristic, not a forecast or objective grade."""

from devlens.core.models import Finding

WEIGHTS = {"info": 0, "low": 1, "medium": 3, "high": 8, "critical": 13}


def estimate(findings: list[Finding]) -> dict[str, int | str]:
    points = sum(WEIGHTS[f.severity] for f in findings)
    return {
        "points": points,
        "risk_index": min(100, points),
        "estimated_review_minutes": points * 15,
        "formula": "sum(severity weights: info=0, low=1, medium=3, high=8, critical=13); "
        "risk_index=min(100,points); review_minutes=15*points. "
        "Heuristic triage only, not measured remediation effort.",
    }
