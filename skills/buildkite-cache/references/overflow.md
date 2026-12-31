| Flag | Default | Environment variable | Description |
|------|---------|---------------------|-------------|
| `--name` | all caches | `BUILDKITE_CACHE_NAMES` | Cache name to process; repeatable |
| `--registry` | `~` | `BUILDKITE_AGENT_CACHE_REGISTRY` | Cache registry slug; `~` selects the cluster's default registry |
| `--cache-store-url` | — | `BUILDKITE_AGENT_CACHE_STORE_URL` | Blob store URL, e.g. `s3://my-cache-bucket` |
| `--cache-config-file` | `.buildkite/cache.yml` or `.buildkite/cache.yaml` | `BUILDKITE_CACHE_CONFIG_FILE` | Path to the cache configuration file |
| `--concurrency` | `2` | `BUILDKITE_CACHE_CONCURRENCY` | Number of caches processed in parallel |
| `--cache-fail-on-error` | `false` | `BUILDKITE_AGENT_CACHE_FAIL_ON_ERROR` | Fail on per-cache errors, not ordinary misses |
| `--force` | `false` | — | Save only: replace the entire entry without bypassing registry policy |

Behavioral guarantees to rely on:

- **Save skips existing entries by default.** Prefer a new key for new content. Reserve `--force` for intentional replacement. Concurrent saves can race; the last commit wins.
- **Misses succeed.** A missing entry, missing archive, digest mismatch, or failed archive verification counts as a miss. Write steps so they work from an empty cache.
- **Per-cache errors are best-effort by default.** A missing save target or store access failure can log a warning and exit successfully. Use `--cache-fail-on-error` to surface these in CI. Configuration loading failures and restore failures during cleanup or extraction remain fatal: targets may be partially restored.

Because nothing invokes these commands automatically, the standard placements are inline in the command step (as in Quick Start) or in repository `pre-command` / `pre-exit` hooks for pipelines with many steps sharing the same caches. A `pre-exit` hook also runs after failed steps, and because save skips existing entries, saving a partially built path can poison the key until it expires — guard hook saves with the command's exit status:

```bash
#!/bin/bash
# .buildkite/hooks/pre-exit
if [ "${BUILDKITE_COMMAND_EXIT_STATUS:-1}" -eq 0 ]; then
  buildkite-agent cache save
fi
```

## Storage and Registries

Cache entry metadata lives in a **cache registry** in Buildkite; the archived bytes live in a **cache store**. Registries are scoped to a cluster, and the default registry slug `~` resolves to the cluster's default registry — most setups never need `--registry`.

**Hosted agents:** zero configuration. The registry and cache store are provided; `buildkite-agent cache save`/`restore` work out of the box.

**Self-hosted agents:** set the same `BUILDKITE_AGENT_CACHE_STORE_URL` on every agent using the registry, in trusted agent configuration:

```bash
#!/bin/bash
# Agent-level environment hook
export BUILDKITE_AGENT_CACHE_STORE_URL="s3://my-cache-bucket/buildkite?region=us-east-1"
```

Uploads and downloads go directly between the agent and the bucket using ambient credentials (the AWS default credential chain — instance profile, IRSA, or environment variables). Buildkite never receives the cached bytes and issues no storage credentials. Grant agents `s3:GetObject` and `s3:PutObject` on the bucket (these also authorize the self-copy the agent performs to refresh object timestamps). `file:///some/path` URLs work for local testing. Blob lifecycle in the bucket is the operator's responsibility — add an S3 lifecycle rule keyed on last-modified time. The agent refreshes last-modified on restore to keep hot blobs alive, but the refresh is best-effort: failures are ignored and objects over S3's 5 GB CopyObject limit cannot be refreshed, so a lifecycle rule can still expire a regularly restored large cache. Size lifecycle windows generously.

The default unrestricted registry policy shares matching entries across the cluster. Configure **save and restore policies** on the registry, not in `.buildkite/cache.yml`. Never let untrusted jobs write entries trusted jobs restore. Branch names alone are not a trust boundary: forks can use the same names. Isolate store credentials too, since direct bucket access bypasses registry rules. Never cache secrets. Entries expire three days after creation or the last exact restore; fallback restores refresh neither registry expiry nor S3 retention.

## Common Mistakes

| Mistake | What happens | Fix |
|---------|-------------|-----|
| Cache name with hyphens (`node-modules`) | Validation error — names allow only letters, numbers, and underscores | Use `node_modules` or `node` |
| Both `.buildkite/cache.yml` and `.buildkite/cache.yaml` exist | Error: "found multiple cache configuration files" | Keep exactly one |
| Running `cache save` before the target path exists | No entry is saved, even if the command exits successfully | Run save after the install/build step that creates the path |
| Expecting `cache save` to update an existing entry | Save skips silently ("Cache already exists"); stale content persists | Make content changes flow into the key via a `checksum` part, or bump a literal version part |
| Expecting the pipeline-level `cache:` key or cache plugin to drive these commands | Nothing happens — they are separate systems; the commands read only `.buildkite/cache.yml` | Define caches in `.buildkite/cache.yml` and invoke `buildkite-agent cache restore`/`save` explicitly |
| No `fallback_limit` on any key part | Any lockfile change is a total miss and a full cold install | Set `fallback_limit: true` on the last stable part (usually `arch`) so the checksum becomes optional for fallback |
| Failing the step when restore reports a miss | Builds break on cold caches, which are normal | Treat a miss as a slow path, never an error; write steps to work from empty |
| Caching platform-specific content without `{ agent: os }`/`{ agent: arch }` in the key | A cache saved on linux/amd64 restores onto darwin/arm64 and breaks the build | Include os and arch parts for any compiled or native content |

## Additional Resources

### Reference Files
- **`references/configuration-reference.md`** — Complete key-part semantics, checksum globbing rules, store URL options (S3 query parameters), environment variables, and save/restore lifecycle details

### Examples
- **`examples/cache.yml`** — Multi-language cache configuration (Node.js, Ruby, Go) with fallbacks

## Further Reading

- [Buildkite Cache](https://buildkite.com/docs/pipelines/configure/cache) — prerequisites, storage, and registry policies
- [Agent cache commands](https://buildkite.com/docs/agent/cli/reference/cache) — current flags and exit behavior
- [Caching best practices](https://buildkite.com/docs/pipelines/best-practices/caching) — overview of all Buildkite caching mechanisms
- [Buildkite hosted agents](https://buildkite.com/docs/agent/buildkite-hosted) — hosted agent setup
- [Cache volumes](https://buildkite.com/docs/agent/buildkite-hosted/cache-volumes) — the separate hosted-agent volume caching mechanism
