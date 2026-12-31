# Overflow

- **`docker system prune`** — deletes stopped containers, unused networks, dangling images, and build cache; `-a` also deletes unused tagged images, and `--volumes` also deletes unused *anonymous* volumes (named volumes are untouched — deleting those needs a separate `docker volume rm`).
- **`docker rmi` / `docker image rm`** — deletes a specific image; see the reference for `-f`'s exact (partly unverified) override behavior on multi-tag/referenced images.
- **`docker image prune -a`** — deletes every image not referenced by any container, running or stopped, not just dangling ones.
- **`docker network rm`** — deletes the specifically named network(s) passed as arguments; see the reference for how its `-f` flag differs from `docker context rm -f` below.
- **`docker network prune`** — deletes every custom network not attached to a container.
- **`docker builder prune`** — clears the BuildKit cache; `-a`/`--all` also removes internal helper/frontend images and cache shared with other build outputs, forcing a cold rebuild for anyone using that cache.
- **`docker buildx rm`** — removes a builder *instance*, distinct from the cache `docker builder prune` clears — see the reference for flag details.
- **`docker context rm`** — deletes a context's local connection config; doesn't affect remote resources but may not be trivially reconstructable. Unlike `docker network rm -f` above, `docker context rm -f` genuinely forces removal even if the context is currently in use.
- **`docker volume rm` / `docker volume prune`** (standalone, no Compose project in play) — deletes volume data directly and irreversibly; `docker volume prune -a`/`--all` widens the default anonymous-only scope to named volumes too. For a Compose project's own volumes, use `docker-compose-patterns` instead (see Related skills); for a volume declared `external: true` in a compose.yaml but not managed by that Compose project, this skill's guidance applies since Compose won't touch it via `down -v`.

## Related skills

- For Compose-specific destructive commands (`docker compose down -v`, `docker compose rm -v`, `docker volume rm`/`docker volume prune` in a Compose context), use `docker-compose-patterns` — it owns that guidance in full detail; this skill only indexes it. This skill owns the standalone (non-Compose) case for `docker volume rm`/`docker volume prune` itself — see Core guidance and `references/docker-cli-destructive-commands.md`.
- For Dockerfile internals, build caching, and image size optimization (non-destructive concerns), use `docker-build-strategies`.
- For first-time Docker project scaffolding, use `docker-project-foundations`.
- For sandbox (sbx) destructive commands (`sbx rm`, `sbx prune`), use `docker-sandboxes-lifecycle` — it owns that guidance in full detail; this skill only indexes it. Docker Desktop destructive-command guardrails will live in their own skill once merged (see `references/cross-skill-destructive-command-index.md` for tracking status); do not assume their content until that skill ships.

## References

- `references/docker-cli-destructive-commands.md` — Per-command breakdown of exact flags, what's deleted, and the safe/scoped alternative for each generic Docker CLI destructive command.
- `references/cross-skill-destructive-command-index.md` — Cross-product table of destructive commands across all Docker skills, including a pending placeholder for Docker Desktop.

## Assets

This skill has no bundled assets.

## Checks

- `checks/verification.md` — Manual review runbook, including example bad/good dialogues for handling destructive-command requests.
