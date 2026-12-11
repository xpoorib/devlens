# Security policy

## Reporting

Use the repository's GitHub private vulnerability reporting feature when enabled.
If unavailable, open a minimal issue requesting a private channel, without exploit
details, credentials or private source. Do not post real secrets in public issues.
Only the latest 0.1 release is currently maintained; no response SLA is promised.

## Trust boundaries

- Analysis never executes/imports target code or invokes its package managers.
- Ordinary traversal refuses symlinks, skips common generated directories, caps
  files and reads and uses UTF-8/binary checks. This is **not a sandbox** against
  a hostile process mutating paths concurrently. Scan a stable, unprivileged copy.
- Do not run DevLens as administrator/root over untrusted trees. For hostile
  repositories use a container with read-only mounts, no credentials or network.
- Only scanned working-tree files are checked; excluded content and git history
  may contain secrets. A clean report is not certification.
- Secret finding evidence is redacted. Reports/history still contain project
  metadata (paths, names, counts); keep them private where necessary.
- By default no network and no persistent history are used. `--audit` transmits
  package coordinates to OSV; `--ai --consent-ai` sends only aggregate counts to
  the configured endpoint. Providers can retain data according to their policies.
- AI is untrusted advisory text and cannot execute commands or change findings.
  Model output can be misleading; review it as untrusted prose.
- `--output` explicitly creates a file without overwriting existing targets;
  `--record` explicitly creates/updates SQLite summaries, including absolute root
  paths. Choose trusted output and history locations with appropriate OS access.

These heuristics cannot find every vulnerability or credential. If a credential
is real, revoke it first, then remove it from current files and repository history.
