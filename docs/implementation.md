# Implementation log

Phase 1: typed report contracts, bounded scanner, nested gitignore support,
symlink avoidance, manifest-based framework hints and CLI foundation.

Phase 2: Python local AST import graph and SCC cycle detection; offline Python,
npm, Cargo and Go manifest parsing; npm, Poetry and Cargo lockfile inventory.
Unsupported lockfile formats explicitly report coverage warnings.

Phase 3: bounded exact normalized block duplication, file/function size,
Python AST decision complexity and conservative unused import hints. Debt uses
published severity weights and explicitly labels time estimates as heuristics.

Phase 4: redacted local credential signatures, debug configuration hints,
explicit opt-in OSV verified package-coordinate queries, Markdown/JSON/terminal
and graph exports, SQLite summary history. Offline runs never query a service.

Phase 5: provider protocol and Ollama/OpenAI-compatible HTTP adapters. Explicit
--ai and --consent-ai required; --no-ai overrides them. Payload is aggregate
counts only, never file paths, source, findings text or dependency names. AI
advisories are labeled unverified and cannot modify deterministic findings.

Phase 6: optional Tree-sitter JavaScript relative-import graphs, polyglot fixture,
CLI/error/redaction/network-isolation tests, mocked OSV and AI clients, Linux and
Windows CI matrices, minimal-install CI, release artifact build workflow,
methodology/privacy/contribution docs. Real external services are not required by
tests. Live provider calls are not validated in the restricted build environment.

## Local validation

- Full installation: 26 pytest tests passed, including optional Tree-sitter.
- Clean core-only virtual environment: 25 passed, 1 optional-parser test skipped.
- Ruff lint and formatting checks passed.
- Wheel and source distribution built successfully; Twine metadata checks passed.
- End-to-end self-analysis and installed-wheel fixture scan completed as JSON.
- Remote CI matrix and real OSV/model providers were not executed locally.
