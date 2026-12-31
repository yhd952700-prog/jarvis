# Tracking-ref check 2026-12-26

Read-only audit at integration `d575f9839` (~2026-12-26 20:28 UTC).
No fetch, no push, no tracking ref deleted, no config changed.

## Measured

- 68 remote-tracking refs total: github-public 16, github-build 2,
  origin 49 plus the `origin/HEAD` symbolic ref (-> origin/jarvis-s3).
- github-public/main tracking head `54aae08a7`, matching the live public
  main recorded by remote-check the same day; 11 dependabot tracking
  refs, 1 fix branch, 3 winrunner branches.
- github-build tracking refs (fix/v1-full-repair, jarvis-v1-rebuild)
  point at a deleted repository (remote-check: Repository not found);
  they are dead weight but deleting them is a cleanup decision, not
  done here.
- origin is a local path (recovery/YHD-s3), so its 49 tracking refs
  mirror an old local tree, not GitHub; origin/main `5c8f6c997` is far
  behind github-public/main. Bare `git push origin` never reaches
  GitHub; public sync names github-public plus branch ref explicitly.
- Upstream wiring: 5 branches with upstream, gone 0. Four sync/*
  snapshot branches track github-public/main and sit behind 277-301
  (expected: snapshots of older public heads, content lives in the
  public repo); jarvis-s3 tracks origin/jarvis-s3. All other local
  batch branches have no upstream by design - upstream presence is
  not a liveness signal.
- fetch.prune unset, so stale tracking refs (remote-check counted 3
  stale public + 2 unfetched live branches) accumulate until a prune;
  prune/dead-remote removal stays on the Hughes-approved cleanup list
  (rule 10), not executed here.

## Conclusion

Tracking refs are consistent with the remote-check findings: public
tracking is current, dead github-build refs and stale origin mirror
are known and registered, nothing silently points at the wrong place.
Cleanup (prune, dead remote, fetch.prune=true) waits for Hughes
approval per the remote-check list.
