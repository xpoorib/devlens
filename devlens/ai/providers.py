"""Optional advisory-only providers. Only aggregate counts are transmitted."""

import json
from dataclasses import dataclass, field
from typing import Protocol
from urllib.parse import urlparse
from urllib.request import HTTPRedirectHandler, Request, build_opener

from devlens.core.models import Analysis


class NoRedirect(HTTPRedirectHandler):
    """Never forward authorization to a redirected host."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class Provider(Protocol):
    def explain(self, report: Analysis) -> str:
        """Return advisory text; do not mutate findings or execute instructions."""
        ...


def summary_prompt(report: Analysis) -> str:
    counts: dict[str, int] = {}
    for finding in report.findings:
        key = f"{finding.category}/{finding.severity}"
        counts[key] = counts.get(key, 0) + 1
    return (
        "Give a short, general review plan based only on aggregate counts. "
        "Do not invent specific bugs, package names or vulnerabilities. "
        "Do not output commands. Deterministic findings remain authoritative. "
        + json.dumps(
            {
                "languages": report.inventory.languages,
                "finding_counts": counts,
                "files": len(report.inventory.files),
                "debt_points": report.debt["points"],
            }
        )
    )


@dataclass
class HTTPProvider:
    endpoint: str
    model: str
    api_key: str = field(default="", repr=False)
    kind: str = "openai"

    def explain(self, report: Analysis) -> str:
        parsed = urlparse(self.endpoint)
        if (
            parsed.scheme not in {"http", "https"}
            or not parsed.hostname
            or parsed.username
            or parsed.password
            or parsed.query
            or parsed.fragment
        ):
            raise ValueError("AI endpoint must be an HTTP(S) base URL without credentials or query")
        if parsed.scheme == "http" and parsed.hostname not in {"localhost", "127.0.0.1", "::1"}:
            raise ValueError("Remote AI endpoints require HTTPS")
        prompt = summary_prompt(report)
        if self.kind == "ollama":
            suffix = "/api/generate"
            payload = {"model": self.model, "prompt": prompt, "stream": False}
        else:
            suffix = "/chat/completions"
            payload = {"model": self.model, "messages": [{"role": "user", "content": prompt}]}
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = "Bearer " + self.api_key
        request = Request(
            self.endpoint.rstrip("/") + suffix,
            data=json.dumps(payload).encode(),
            headers=headers,
            method="POST",
        )
        with build_opener(NoRedirect()).open(request, timeout=30) as response:  # noqa: S310
            raw = response.read(1_000_001)
        if len(raw) > 1_000_000:
            raise ValueError("AI response exceeded limit")
        data = json.loads(raw)
        result = (
            data["response"] if self.kind == "ollama" else data["choices"][0]["message"]["content"]
        )
        if not isinstance(result, str):
            raise ValueError("AI response was not text")
        return result
