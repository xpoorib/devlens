# Contributing

Welcome! Discuss major features in an issue before implementation. Small bug fixes
and documentation improvements can go straight to a pull request.

1. Use Python 3.11+, create a virtual environment and install `-e '.[dev,parsing]'`.
2. Add focused tests using temporary paths or `tests/fixtures`; never use genuine
   credentials, paid APIs or unmocked network services in tests.
3. Run `pytest -q`, `ruff check .` and `ruff format --check .`.
4. Document language coverage, false positives, privacy boundaries and score rules.
5. Submit a PR describing behavior changes, limitations and test evidence.

Keep analyzers independent from CLI rendering. Use type hints and Pydantic public
contracts. Never execute scanned code, silently enable network requests or put
raw secret matches in logs. Introduce optional ecosystem support progressively,
without claiming unsupported coverage. Security reports follow SECURITY.md.
