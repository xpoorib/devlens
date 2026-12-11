from devlens.dependencies.inspector import inspect
from devlens.scanners.project import scan


def test_manifests(tmp_path):
    (tmp_path / "requirements.txt").write_text("requests==2.32.0\n-r private.txt\n")
    (tmp_path / "package-lock.json").write_text(
        '{"packages":{"node_modules/a":{"version":"1.0.0"}}}'
    )
    (tmp_path / "Cargo.toml").write_text('[dependencies]\nserde = "1"\n')
    (tmp_path / "go.mod").write_text("module example.com/a\nrequire (\nexample.com/b v1.0.0\n)")
    deps, warnings = inspect(scan(tmp_path))
    assert not warnings
    assert {d.ecosystem for d in deps} == {"PyPI", "npm", "crates.io", "Go"}
    assert next(d for d in deps if d.name == "a").direct is False
    assert next(d for d in deps if d.name == "requests").version == "2.32.0"


def test_bad_manifest(tmp_path):
    (tmp_path / "package.json").write_text("{broken")
    assert inspect(scan(tmp_path))[1]


def test_source_url_credentials_redacted(tmp_path):
    (tmp_path / "requirements.txt").write_text("pkg @ https://user:private@example.com/pkg.whl")
    dependencies, _ = inspect(scan(tmp_path))
    assert "private" not in dependencies[0].model_dump_json()
