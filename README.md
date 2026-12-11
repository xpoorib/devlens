# DevLens

**Local-first developer intelligence. No AI key required.**

DevLens inventories repositories, maps supported imports, inspects dependencies,
and produces evidence-backed maintainability and security hints. Analysis is
read-only by default and never imports or executes scanned project code.

DevLens 0.1 is an extensible first release, not a replacement for a compiler,
security audit, dependency resolver or language server. Coverage is explicit in
every report. No findings does **not** mean no bugs or vulnerabilities.

## Install

Python **3.11+** is required. From a checkout:

```sh
python -m venv .venv
# Linux/macOS
. .venv/bin/activate
# Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install -e .
devlens version
```

Optional JavaScript architecture parsing:

```sh
python -m pip install -e '.[parsing]'
```

No service, API key, database or model download is required for core features.

## Quick start

```sh
devlens scan .
devlens analyze . --no-ai
devlens architecture . --format graph --output architecture.json
devlens dependencies . --format json
devlens quality . --exclude 'generated/' --exclude '*.min.js'
devlens security .
devlens report . --format markdown --output devlens-report.md
devlens analyze . --record
devlens history
```

Output files are created **exclusively**: DevLens refuses to overwrite an existing
file. Pick a new filename or remove the old report yourself. `--output` with
terminal format creates Markdown. JSON and Markdown stdout remain usable in
pipelines; progress and diagnostics go to stderr. `--quiet` suppresses terminal
summaries but not explicitly requested machine-readable output or errors.

## Features and coverage

| Area | Implemented | Boundaries |
| --- | --- | --- |
| Inventory | Extension-based languages; manifest/framework hints; nested `.gitignore`; exclusions; monorepo hints | Hints are not runtime verification; no global gitignore or `.git/info/exclude` |
| Python architecture | AST local imports, `src/` layout, relative imports, SCC cycles, degree-based coupling | No dynamic imports, runtime path edits, namespace-root inference or external resolution |
| JavaScript architecture | Optional Tree-sitter static relative imports and re-exports; SCC cycles | Install parsing extra; no TypeScript graph, `require`, aliases or bundler resolution |
| Python dependencies | PEP 621 dependencies/extras, Poetry dependency groups, requirements pins, Poetry lock entries | No recursive `-r`, pip environment resolution, Pipfile parsing or platform marker evaluation |
| JavaScript dependencies | package.json sections; npm v1/v2/v3 lock entries | pnpm/yarn lockfiles detected but not parsed |
| Rust dependencies | Cargo top-level dependency tables and Cargo.lock entries | No target-specific/workspace dependency inheritance or feature resolution |
| Go dependencies | `go.mod` require and indirect entries | No replace/exclude resolution; go.sum inventory only |
| Quality | Source size, repeated normalized blocks; Python function size, decision complexity, possible unused imports | Heuristics; not a type checker; duplicate detection misses shifted/renamed blocks |
| Security | Redacted private-key/token/credential signatures and Python debug settings | Working tree only; not a complete secret scanner or exploit verifier |
| Vulnerabilities | Explicit `--audit` OSV queries for exact pinned versions | Online opt-in; does not infer vulnerabilities offline; no freshness checks |
| Reports | Rich terminal, structured JSON, Markdown, JSON architecture graph and debt summary | Static reports; no web dashboard |
| History | Opt-in SQLite summaries | No source, raw matches or full report stored |
| AI | Optional Ollama/OpenAI-compatible general review plans | Aggregate counts only; unverified advisory text, never authoritative findings |

Lock entries are labeled lock/indirect because direct reachability is not inferred.
Requirements with ranges do not produce an invented installed version. A pinned
manifest version is a declared coordinate, not proof that it is installed.
Framework detection uses manifest markers and can produce false positives.

## CLI reference

`devlens COMMAND [PATH] [OPTIONS]` (PATH defaults to `.`)

| Command | Purpose |
| --- | --- |
| `scan` | Inventory files, languages, configurations, frameworks and monorepo hints |
| `analyze` | Run all deterministic checks |
| `architecture` | Local import graphs, cycles and Python coupling |
| `dependencies` | Manifest and supported lockfile inspection |
| `quality` | Size, duplication and Python quality checks |
| `security` | Local signature checks, always redacted |
| `report` | Full analysis, suitable for export |
| `history` | List recorded summary runs |
| `version` | Installed version |

Analysis commands accept:

- `--format/-f terminal|json|markdown|graph`
- `--output/-o PATH`: create a new report, never overwrite
- `--exclude PATTERN`: repeatable gitignore-style exclusion
- `--no-ai`: force deterministic-only execution, overriding `--ai`
- `--verbose/-v`, `--quiet/-q`
- `--record`, `--database PATH`: opt into SQLite summary persistence
- `--audit`: only analyze/report/dependencies; consent to OSV package queries
- `--ai --consent-ai`: request an aggregate-only AI advisory

`history` accepts `--database`, `--format terminal|json`, and `--limit 1..1000`.
Use `devlens COMMAND --help` for details. Successful analysis exits 0 even if it
finds issues. Usage errors exit 2; filesystem/analysis failures exit 1. There is
currently no severity-based CI exit policy.

## Terminal demonstration

Run the committed fixture yourself (results are generated from its real files):

```sh
devlens scan tests/fixtures/polyglot
devlens architecture tests/fixtures/polyglot --format graph
```

Its Python graph includes `app → helper`; inventory identifies Python,
JavaScript, a React manifest hint and multiple package roots. Rich terminal
output includes a severity-colored findings table, confidence, debt points and
coverage notes. Use JSON for the complete inventory and structured evidence:

```sh
devlens analyze . --format json > /tmp/devlens-analysis.json
```

Every finding includes `id`, `category`, `severity`, `description`, optional
`file`/`line`, `evidence`, `confidence`, and `action`. Security evidence describes
the matched signature, **never the matched value**. Dependency source URLs are
redacted to avoid exposing credentials or signed queries.

## Explainable debt

Debt is a **triage heuristic**, not a measured quality grade or remediation quote:

- Severity weights: info=0, low=1, medium=3, high=8, critical=13.
- Points = sum of weights across the enabled findings.
- Risk index = min(100, points).
- Estimated review minutes = points × 15 (unvalidated planning placeholder).

Findings may overlap; points are not deduplicated across different rules. Compare
runs with the same enabled checks and exclusions. Thresholds and decision-count
rules are documented in [analysis methodology](docs/methodology.md).

## Privacy and optional network access

Default analysis is offline. It never runs pip, npm, Cargo, Go tools or project
hooks and never installs project dependencies. It skips symlinks, common build
and vendor directories, files over 1 MB and files beyond a 50,000-file inventory
cap. Text analysis skips binary and invalid UTF-8 content. Excluded files are
not security-scanned, and git history is not inspected.

`--audit` sends **package names, ecosystems and exact versions** to
`https://api.osv.dev/v1/query`. Do not enable it for confidential package names
without appropriate permission. At most 100 unique pinned coordinates are queried,
with a five-second timeout each. Network failure means **unknown**, not safe.
Withdrawn OSV entries are ignored; advisory matches include the advisory ID.
Reported `high` severity is a DevLens triage default, **not** an invented CVSS score.
OSV is an external vulnerability database integration; DevLens does not currently
invoke third-party executable security scanners.

Reports include file paths and dependency names. Treat them as potentially
sensitive project metadata. Avoid analyzing a tree being modified by an adversary:
path checks reduce ordinary symlink risk but are not an OS-level sandbox against
concurrent filesystem replacement attacks. See [SECURITY.md](SECURITY.md).

## Optional AI configuration

Ollama example (start/install Ollama separately; DevLens never downloads models):

```sh
export DEVLENS_AI_PROVIDER=ollama
export DEVLENS_AI_ENDPOINT=http://localhost:11434
export DEVLENS_AI_MODEL=your-installed-model
devlens analyze . --ai --consent-ai
```

OpenAI-compatible API:

```sh
export DEVLENS_AI_PROVIDER=openai
export DEVLENS_AI_ENDPOINT=https://your-provider.example/v1
export DEVLENS_AI_MODEL=your-model
# Set DEVLENS_AI_KEY through your shell/secret manager, not in a repository.
devlens analyze . --ai --consent-ai --format markdown
```

Only aggregate file/language/finding counts and debt points are sent. No source,
paths, dependency names or finding text is uploaded. Remote endpoints require
HTTPS; loopback HTTP is permitted for local models. HTTP redirects are refused
to protect authorization headers. Requests have a 30-second timeout and 1 MB
response cap. Failures preserve deterministic results. `--no-ai` always disables
AI. Output is labeled unverified, never executed, never used to change findings
and never allowed to modify source files. New adapters implement `Provider`.

## Architecture

```text
devlens/
  cli/           Typer options, Rich presentation
  core/          Pydantic contracts and orchestration
  scanners/      bounded inventory, ignore handling, safe text reads
  analyzers/     quality heuristics and transparent debt scoring
  dependencies/  offline parsers and opt-in OSV client
  architecture/  Python AST and optional JavaScript Tree-sitter graphs
  security/      redacted local security indicators
  ai/            optional provider-independent advisory adapters
  reports/       Markdown, graph JSON, terminal rendering
  storage/       opt-in SQLite summary history
  utils/         extension namespace for shared utilities
```

The `Analysis` model is the serialization boundary (`schema_version="1"`).
Analyzers consume inventories, return structured data and never invoke project
code. NetworkX uses strongly connected components rather than enumerating all
cycles, avoiding exponential cycle output. Tests use temporary repositories and
committed polyglot fixtures; no paid service or AI key is needed.

## Development and contribution

```sh
python -m pip install -e '.[dev,parsing]'
pytest -q
ruff check .
ruff format --check .
```

See [CONTRIBUTING.md](CONTRIBUTING.md), [methodology](docs/methodology.md) and
[implementation log](docs/implementation.md). GitHub Actions runs tests on Linux
and Windows with Python 3.11–3.13. Release preparation builds wheel/sdist artifacts
through a manual workflow; nothing publishes to PyPI automatically.

## Roadmap

- pnpm/yarn parsing, Cargo workspace inheritance, richer Go resolution.
- TypeScript and additional Tree-sitter language architecture adapters.
- Registry freshness checks with explicit online consent and reliable comparison.
- Opt-in external scanner adapters, baselines and severity-based exit policies.
- Stronger lexical scope analysis, near-duplicate detection and incremental scans.
- Configurable budgets, history comparison and richer graph exports.

## License

[MIT](LICENSE). No telemetry, no required hosted backend.
