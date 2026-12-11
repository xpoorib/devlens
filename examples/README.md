# Practical recipes

```sh
# Review a repo before changing it (no execution, no upload).
devlens analyze /path/to/repo --no-ai

# Save a full structured report outside the scanned tree.
devlens report . --format json --output /tmp/devlens-review.json

# Only Python/optional JS architecture; graph is directed JSON nodes/edges.
devlens architecture . --format graph --output /tmp/devlens-architecture.json

# Compare counts manually over locally recorded runs.
devlens analyze . --record
devlens history --format json

# Explicit online package-coordinate vulnerability lookup.
devlens dependencies . --audit --format markdown
```

Use a new output filename each run: existing files are never overwritten.
The fixture in `tests/fixtures/polyglot` is a tiny reproducible target, not an
installed application. Tests create their own malformed/security inputs at runtime.
