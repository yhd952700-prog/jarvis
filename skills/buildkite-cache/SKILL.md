---
name: buildkite-cache
description: "This skill should be used when the user asks to \"set up Buildkite Cache\", \"cache dependencies between builds\", \"speed up builds with caching\", \"write a .buildkite/cache.yml\", \"configure cache keys\", \"add cache fallbacks\", or \"save and restore caches in a Buildkite job\". Also use when the user mentions buildkite-agent cache save, buildkite-agent cache restore, .buildkite/cache.yml, cache_key, target_paths, fallback_limit, checksum cache keys, cache registries, or BUILDKITE_AGENT_CACHE_STORE_URL."
license: MIT
source_tier: third_party
category: operations
capabilities: []
allowed-tools: []
metadata:
  upstream_repo: "buildkite/skills"
  upstream_commit: 5fce5a4ed0c84566d4aff4e5efa340834b768a32
  upstream_path: skills/buildkite-cache/SKILL.md
  extraction: 'SKILL.md + references/*.md only; scripts/agents/assets/host references stripped; see skills/NOTICE.md'
---

> **Jarvis gate:** Design/review first; live cache changes, purges, and spend Hughes-approved; measured hit rates only.

# Buildkite Cache

Buildkite Cache is file-based caching built into the agent: `buildkite-agent cache save` and `buildkite-agent cache restore` archive and restore directories between builds, keyed by a structured cache key defined in `.buildkite/cache.yml`. This skill covers the configuration format, cache key and fallback semantics, the CLI commands, and storage setup.

> Use clustered agents running Buildkite agent v4.0.3 or later. Hosted agents receive a cache store automatically. Configure a shared store for self-hosted agents (see Storage below).

> For the `cache` Buildkite plugin, the pipeline-level `cache:` key, and hosted agent cache volumes, see the **buildkite-pipelines** skill. Those are separate caching mechanisms; Buildkite Cache does not read the pipeline `cache:` attribute.

## Quick Start

Define caches in `.buildkite/cache.yml` at the repository root:

```yaml
caches:
  - name: node
    cache_key:
      - node
      - { agent: os }
      - { agent: arch, fallback_limit: true }
      - { checksum: package-lock.json }
    target_paths:
      - .npm-cache/_cacache
```

Call the commands inside a job step — nothing runs automatically:

```yaml
steps:
  - label: ":nodejs: Test"
    command: |
      set -e
      buildkite-agent cache restore --name node
      npm ci --cache .npm-cache
      buildkite-agent cache save --name node
      npm test
```

Use a job-private checkout. Point npm at `.npm-cache` and save only its download cache (`_cacache`), not debug logs or a shared `~/.npm`. Ignore `.npm-cache/` in version control. `npm ci` deletes `node_modules` before installing, so caching it directly is wasted work. A cold install populates the download cache. When the lockfile changes, `fallback_limit` on `arch` lets restore reuse downloads for the same OS and architecture, then save under the new checksum. Always run the installer, even on a hit.

Run `cache save` immediately after the step that produces the cached paths. Save checks for an existing entry first and skips the upload when the key already exists, so calling it on every build is cheap.

## Cache Configuration File

The commands read `.buildkite/cache.yml` or `.buildkite/cache.yaml` (exactly one must exist — two is an error), or an explicit path from `--cache-config-file` / `BUILDKITE_CACHE_CONFIG_FILE`.

Each entry under `caches:` defines one named cache:

| Field | Required | Constraints |
|-------|----------|-------------|
| `name` | yes | Letters, numbers, and underscores only (`^[a-zA-Z0-9_]+$`) |
| `cache_key` | yes | Ordered, non-empty list of key parts; at most one part may set `fallback_limit: true` |
| `target_paths` | yes | Non-empty set of files or directories to cache; order-insensitive, no duplicates; must not be `~`, `.`, or `/` themselves |

### Cache key parts

`cache_key` is an ordered list. Each part is one of:

| Part | Resolves to |
|------|-------------|
| `some-literal` | The literal string itself — use for a version prefix like `v1` |
| `{ agent: os }` | Agent operating system (`linux`, `darwin`, `windows`) |
| `{ agent: arch }` | Agent CPU architecture (`amd64`, `arm64`) |
| `{ agent: branch }` | `BUILDKITE_BRANCH` |
| `{ agent: pipeline }` | `BUILDKITE_PIPELINE_SLUG` |
| `{ agent: step }` | `BUILDKITE_STEP_KEY` (falls back to `BUILDKITE_STEP_ID`) |
| `{ env: SOME_VAR }` | Export a non-empty value before both commands. Never put secrets in keys |
| `{ checksum: package-lock.json }` | SHA-256 over the matched file contents |
| `{ checksum: [go.sum, "**/go.mod"] }` | One combined SHA-256 over all files matched by the paths and globs |

Checksum paths are resolved relative to the working directory and support `*`, `**`, and `?` globs. All matched files are deduplicated, sorted, and hashed into a single digest, so the part changes when any matched file changes. A literal (non-glob) path must exist and be a regular file; a checksum whose patterns match no files at all is an error.

Include `{ agent: os }` and `{ agent: arch }` in any cache holding compiled or platform-specific content (native node modules, Go build caches, gems with extensions). Omit them only for caches that are genuinely platform-independent.

### Target paths

`target_paths` may be relative to the working directory, absolute, or `~`-prefixed (home directory). Absolute paths restore to the same absolute location. At save time every target path must exist. Restore replaces each target rather than merging. Use disjoint, job-private directories: restoring into a shared path can delete another job's files. A miss leaves existing files untouched.

## Cache Keys and Fallback Matching

A cache entry is addressed by its `target_paths` set plus the resolved `cache_key` values, scoped to the registry. Registry policies can add further scopes (branch, build, or pipeline) to an entry's address and control which scope candidates restore considers — so identical paths and key values can intentionally miss across branches or pipelines under a scoped policy. Restore looks up entries in two stages:

1. **Exact match** — every key part matches. Reported as a cache hit.
2. **Fallback match** — only when a part sets `fallback_limit: true`. Drop trailing parts one at a time, stopping before the marked part. Restore the newest entry for the first matching prefix.

With no `fallback_limit`, every part is mandatory and only exact matches restore. Restore reports one of three outcomes per cache: hit, fallback used, or miss. A miss is not an error and does not fail the build.

Place the volatile part (usually the `checksum`) last, after the `fallback_limit` marker:

```yaml
cache_key:
  - v1                                  # bump to invalidate all previous entries
  - { agent: os }
  - { agent: arch, fallback_limit: true }
  - { checksum: Gemfile.lock }
```

This restores an exact match when the lockfile is unchanged, and otherwise the newest `v1` + os + arch entry as a warm starting point. Because save skips existing entries, the entry saved under an unchanged key stays as-is; a changed checksum produces a new entry.

To invalidate caches after a toolchain change that the checksum does not capture, bump a literal version part (`v1` → `v2`). Old entries expire automatically after a few days without exact-match restores.

## CLI Commands

Both commands process every cache defined in the config file by default, in parallel. Select only the caches whose inputs and targets belong to the job.

```bash
# Restore all caches defined in .buildkite/cache.yml
buildkite-agent cache restore

# Save only specific caches
buildkite-agent cache save --name node --name gems
```

Common flags:

> Continued in `references/overflow.md` (extracted overflow beyond the 8000-char budget).
