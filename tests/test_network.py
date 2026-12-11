import io
import json
from urllib.error import URLError

import pytest

from devlens.ai.providers import HTTPProvider
from devlens.core.engine import run
from devlens.core.models import Dependency
from devlens.dependencies.audit import audit


def test_osv_verified_and_withdrawn(monkeypatch):
    def response(request, timeout):
        payload = json.loads(request.data)
        assert payload["version"] == "1.0.0"
        return io.BytesIO(
            json.dumps(
                {"vulns": [{"id": "TEST-1"}, {"id": "TEST-2", "withdrawn": "2020"}]}
            ).encode()
        )

    monkeypatch.setattr("devlens.dependencies.audit.urlopen", response)
    dep = Dependency(
        name="test", version="1.0.0", requirement="1.0.0", ecosystem="npm", manifest="package.json"
    )
    findings, warnings = audit([dep, dep])
    assert not warnings
    assert len(findings) == 1
    assert "TEST-1" in findings[0].evidence


def test_network_failure_is_unknown(monkeypatch):
    def fail(*args, **kwargs):
        raise URLError("offline")

    monkeypatch.setattr("devlens.dependencies.audit.urlopen", fail)
    dep = Dependency(name="test", version="1", requirement="1", ecosystem="PyPI", manifest="x")
    findings, warnings = audit([dep])
    assert not findings
    assert "unknown" in warnings[0]


def test_ai_provider(monkeypatch, tmp_path):
    class Opener:
        def open(self, request, timeout):
            payload = json.loads(request.data)
            assert "finding_counts" in payload["messages"][0]["content"]
            return io.BytesIO(b'{"choices":[{"message":{"content":"Review tests"}}]}')

    monkeypatch.setattr("devlens.ai.providers.build_opener", lambda *args: Opener())
    report = run(tmp_path)
    assert HTTPProvider("https://example.com/v1", "model").explain(report) == "Review tests"
    with pytest.raises(ValueError):
        HTTPProvider("http://example.com", "model").explain(report)


def test_offline_never_requests(monkeypatch, tmp_path):
    def fail(*args, **kwargs):
        pytest.fail("Offline analysis attempted network access")

    monkeypatch.setattr("urllib.request.OpenerDirector.open", fail)
    (tmp_path / "requirements.txt").write_text("foo==1.0\n")
    assert run(tmp_path).dependencies
