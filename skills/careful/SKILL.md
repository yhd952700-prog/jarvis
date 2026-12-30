---
name: careful
description: "Safety guardrails for destructive commands: ask before deletes, force-pushes, resets and database destruction. Use for careful mode or warn-before-destructive requests."
version: 1.0.0
author: Garry Tan
license: MIT
source_tier: third_party
category: development
capabilities: []
allowed-tools: []
metadata:
  upstream_repo: "garrytan/gstack"
  upstream_snapshot: "2026-12-30 local snapshot (no .git, commit not recorded)"
  upstream_path: careful/SKILL.md
  extraction: 'SKILL.md only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

<!-- AUTO-GENERATED from SKILL.md.tmpl — do not edit directly -->
<!-- Regenerate: bun run gen:skill-docs -->

# Careful — Destructive Command Guardrails

Safety mode is **active**. You ask before destructive work, whatever tool runs
it. The user can approve any ask.

## SQL that deletes rows

Get a yes before any `DELETE` with or without a `WHERE`, `DROP`, `TRUNCATE` or
`MERGE ... THEN DELETE`, through a shell, a database or MCP tool, a script or a
migration. A `WHERE` doesn't show that the rows are safe to lose.

1. Count the matching rows and check what depends on them (money owed, cascades).
2. Show the exact statement, the count and what you found, then wait. The
   original request is not the yes.
3. After a yes, run it as shown. If the statement or rows change, ask again.

`SELECT`, schema reads and `EXPLAIN` without `ANALYZE` need no ask. Automated checks never see database or MCP tools, or SQL in a file (`psql -f cleanup.sql`):
there, only you ask.

## What to check

Each command in a chain is checked on its own (`&&`, `sudo`, `xargs`,
`bash -c`). Ask before other destructive commands too.

| Asks before | Example |
|-------------|---------|
| `rm -r` of anything but scratch (see below) | `rm -rf /var/data` |
| Deleting or emptying files outside the session folder: `rm`, find's delete actions, `rsync --delete`, `shred`, `unlink`, `truncate -s 0`, deletes in inline Python or Node | `rm -f ~/notes.txt` |
| SQL `DELETE`, `TRUNCATE`, `DROP TABLE`/`DATABASE` through a SQL client | `psql -c "DELETE FROM users WHERE id = 7"` |
| Force-push (`-f`, `+ref`, `--force-with-lease`); remote branch delete | `git push -f origin feature` |
| `reset --hard`, `checkout -f`/`-- paths`, `restore`, `clean -f`/`-i` when there is work to lose; `stash drop`, `worktree remove --force` | `git clean -fdx` |
| History rewrites (`filter-branch`, BFG, `reflog expire --expire=now`) | |
| Database resets (`prisma migrate reset`, `dropdb`, `FLUSHALL`) | |
| Cloud deletes (`terraform destroy`, `aws`/`gcloud`/`az` delete; not dry runs) | |
| `kubectl delete`, `docker rm -f`, `docker system prune` | |

**It can't see** deletes in a script or program, a path another program
works out, new content over an old file, or branches moved in another
repository: there, only you ask. A plain `rm` inside the session folder never
asks, even for one Git doesn't have.

## PowerShell and cmd (Windows)

Also check the PowerShell tool and any `pwsh`/`powershell`/`cmd`
launched from Bash, in any case, with aliases, short parameters (`-r`, `-fo`)
and cmd `^` escapes.

| Pattern | Example |
|---------|---------|
| `Remove-Item`/`rm`/`ri`/`del`/`erase`/`rd`/`rmdir` + `-Recurse` or `-Force` | `gci \| ri -r -fo` |
| cmd `rd /s`, `rmdir /s`, `del /s`, `erase /s` | `cmd /c rd /s /q C:\proj` |
| `Format-Volume`, `Clear-Disk`, `Clear-Content`, `[IO.Directory]::Delete`, `[IO.File]::Delete` | `Clear-Disk -Number 1` |
| `-EncodedCommand`, `iex`, `Start-Process` of a shell, `& $cmd` | `irm $url \| iex` |

**Best-effort on PowerShell.** It can't see a command built at runtime. For a

## Safe exceptions

A recursive delete never asks when every target is scratch: under `/tmp/` or
`/var/tmp/`, a `$(mktemp)` variable, a relative path after `cd` into scratch, a
cache (`~/.cache`, `~/.npm`, etc.), or a build artifact
(`node_modules`, `dist`, `build`, `.next`, `.venv`, etc.). A path containing `..` is never scratch.

## HIGH tier: denied, not asked

A recursive delete of `/`, `~`, a system folder or `~/.ssh`-style personal
folder; a force-push to `main`, `master` or the **default branch**
(`--force-with-lease` is never HIGH); a disk wipe (`dd of=/dev/sda`, `mkfs`).
