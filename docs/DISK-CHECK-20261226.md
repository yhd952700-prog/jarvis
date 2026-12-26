# Disk / quota check — 2026-12-26

Read-only audit at integration `a9e96206c` (claim backend/disk-check
`18c9396209b76f46`). No quota limit probe (standing ban — a probe
once took listeners down), no deletion in this slice;
exports/browser_downloads/trade assets untouched.

## Measured

- `/home/hatch`: 150G total, 97G used, **50G available, 67%**
  (`df -h`, 2026-12-26 ~19:26–19:30 UTC).
- `/tmp`: 512M tmpfs, ~empty (1%). Large temporaries still belong
  on the main disk, never 700MB+ in `/tmp`.
- Inodes: `/home` reports 0/0 (not inode-bound); `/tmp` 1%.
- `quota` command not installed: the per-user quota ceiling cannot
  be read directly. User quota, not filesystem space, remains the
  known binding constraint (Errno 122 history) — ceiling value
  **unverified**, and probing it is banned.
- Registered worktrees: **52** at audit time, down from 266 before
  the B-class recycle execution the same day (238 trees removed,
  disk available 27G/83% -> 50G/66% at that batch's close;
  see `docs/WORKTREE-RECYCLE-EXEC-20261226.md`). Worktrees regrow
  with every local batch; recount live before quoting.
- `du` over programme/your_files/recovery timed out at 60s under
  host load with no output — per-directory sizes **unverified**
  in this slice; do not quote invented splits.

## Rules carried forward

- Cleanup only within Hughes-approved items, item by item for
  anything unique; safety batches cleared directly.
- Worktree recycle: B class only, per-tree ancestor+clean+claim
  re-check, no `--force`, branch retained.
- No quota probes. Errno 122 while `df` shows space = user quota;
  treat as quota event, free approved space, do not test the wall.
