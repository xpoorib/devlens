# Methodology and extension guide

## Inventory

Paths are relative POSIX strings. Files sort deterministically by directory and
name. Language counts count files, not lines or bytes. The scanner prunes built-in
build/vendor/cache exclusions and nested gitignore rules; negation cannot restore
files within a pruned directory (as with normal gitignore traversal). User
exclusions apply last. The public Python `scan` function accepts `max_files` and
`max_bytes`; the CLI currently uses 50,000 and 1,000,000 respectively. Partial
inventories include warnings/counters. Very deep trees can exceed Python's
recursion limit; the CLI exits cleanly with an error rather than returning a
complete-scan claim. Python and JavaScript analysis both impose the text-read cap.

## Architecture

Python module names derive from file paths, with an initial `src/` and trailing
`__init__` removed. Imports resolve against discovered local modules, falling
back to the longest discovered prefix. This is a static approximation; multiple
source roots mapping to the same module name are ambiguous. Type-checking-only
and function-local imports are included. Conditional imports need not execute.
SCC groups of size >1 or explicit self-imports are circular groups, not proof of
runtime failure. Python degree >=10 triggers a coupling hint (in+out degree).
Tree-sitter JavaScript resolves relative .js/.jsx paths and directory index files.
Graph JSON contains directed nodes and edges, without bundler/runtime semantics.

## Quality

- Source file length >500 lines: medium severity, medium confidence.
- Python function span >60 lines: medium severity, medium confidence.
- Python decision complexity >10: medium severity, medium confidence.
- Complexity starts at 1, adds one per if/for/async-for/while/ternary/exception
  handler/comprehension, boolean operands minus one, and match cases minus one.
  Nested function/class/lambda scopes are excluded from their enclosing function.
  This is a documented decision heuristic, not exact McCabe complexity.
- Repeated blocks: remove blank lines and full-line #/slash comments, strip edge
  whitespace, take non-overlapping 12-line blocks >=160 characters, hash with
  language tag. Report identical hashes; no raw block is retained in findings.
  Duplicate examples, license text and generated files can be false positives.
- Possible unused imports: module-level Python imports without static name loads
  or string references. Skip initializer modules, future imports, explicit
  same-name re-exports and dynamic namespace users. Low confidence: no scope or
  side-effect proof. Never auto-remove anything.

Debt scoring uses all enabled findings and weights documented in README. File
count does not normalize the score; larger projects naturally accumulate points.
A module-only run and full analysis therefore cannot be compared as equivalent.

## Security and evidence

Private-key headers, AWS identifier shapes, GitHub token shapes, quoted credential
assignments and Python DEBUG=True settings are local indicators, not verification
of credential validity or exploitability. Matches are redacted at creation; no
raw line enters a finding. OSV responses are evidence of reported package-version
affectedness, not proof of installed or reachable vulnerable code. Reported
confidence describes the rule match, not exploit certainty. No scanner can
promise all secrets are found. Filenames and metadata are not anonymous.

## Extending

Add independent analyzer functions accepting `Inventory`, returning `Finding`
models. Avoid source excerpts and never execute scanned code. New network
integrations must be opt-in, bounded, disclose transmitted fields and handle
failure as unknown. New parsers need malformed-manifest tests. Keep optional
imports behind feature boundaries and update coverage messages and README.
