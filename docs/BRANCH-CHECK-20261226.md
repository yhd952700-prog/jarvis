# Branch check 2026-12-26

Read-only audit at 2026-12-26 ~20:17 UTC, integration head `688c15a3c`
(`integration/jarvis-2.0`). Counts below are the snapshot taken before this
check's own branch was created; creating it made the live totals 2545/2229.
In this check, no branch deleted in this check: deletion is list first, Hughes approves,
then delete (Jarvis rule 10). This document is the classification evidence
for that future list, not a deletion.

## Counts (snapshot)

- Local branches: 2544
- Merged into `integration/jarvis-2.0` (tip is an ancestor): 2228
- Not merged: 316
- Worktrees: 131 (124 branch-bound, 7 detached HEAD)
- Merged and worktree-bound: 106; merged and free: 2122
- Not merged and worktree-bound: 18
- Remote-tracking refs: 68 (origin 50, github-public 16, github-build 2)
- Tags: 3
- Branches with an upstream: 5 of 2544; upstream-gone: 0. Local batch
  branches are not pushed individually, so upstream tracking is not a
  liveness signal here.
- Same-tip duplicate groups: 58, max 5 branches on one tip.
- All branch tips date from 2026-12; oldest unmerged tip 2026-12-15
  (`jarvis-v1-cleanup`).

## Prefix shape

Largest prefixes: `dual-engine` 888, no-slash 283, `feature` 232,
`backend` 120, `fix` 83, `ui` 40, `ci` 38. Unmerged are spread thin
(largest: `dual-engine` 20, `governance` 12, `feature` 10, `sync` 10);
the 10 `sync/*` unmerged branches are public-sync snapshot heads, whose
content lives on the public repo by cherry-pick, so they are expected
not to be integration ancestors.

## Reading the numbers

- A merged, free branch (2122) holds no unique commit: its tip is already
  in integration history. Deleting it loses no code, only the name.
  These are the safe first batch for a future approved cleanup list,
  after re-checking merged+free at deletion time (a branch can gain
  commits, and a worktree can bind it, after this snapshot).
- unmerged is not lost: e.g. `backend/voice-sweep-20261226` is unmerged
  because its content was recovered into integration under a different
  hash (`92b720731`, see ANCESTOR-CHECK-20261226.md). Every unmerged
  branch needs the cherry-equivalence check before any disposition;
  never bulk-delete the 316.
- Worktree-bound branches (124) must not be deleted while bound; recycle
  the worktree first, then re-classify the branch.
- There is no local `main`/`master`; `integration/jarvis-2.0` is the sole
  local integration authority and public `main` is a cherry-pick snapshot.

## Conclusion

Branch count is large but not a correctness risk: 2228 of 2544 are
already ancestors of integration. The cost is listing/lookup noise.
Recommended order when Hughes approves a cleanup list: (1) merged+free
re-verified at deletion time, (2) merged worktree-bound after worktree
recycle, (3) unmerged only after per-branch cherry-equivalence.
