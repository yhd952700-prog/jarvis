# Remote check 2026-12-26

Read-only audit at 2026-12-26 ~20:24 UTC, integration head `249aef8e5`
(`integration/jarvis-2.0`). In this check, no remote deleted, no remote
added, no fetch, no push: remote configuration lives in the shared git
common dir used by every line, and public sync has a single owner
(ci-watch). This document is the classification evidence, not a change.
Deletion follows Jarvis rule 10: list first, Hughes approves, then delete.

## The 3 configured remotes

| Remote | URL | State at audit |
| --- | --- | --- |
| `github-public` | https://github.com/yhd952700-prog/jarvis.git | live; the only public repo |
| `github-build` | https://github.com/yhd952700-prog/jarvis-v1-build-temp.git | dead: `Repository not found` |
| `origin` | `/home/hatch/workspace/recovery/YHD-s3` | local path, HEAD `jarvis-s3` |

- `origin is a local path`, not GitHub. A bare `git push origin` or
  `git pull` talks to the old local recovery tree, never to the public
  repo. Public sync must name `github-public` and the branch ref
  explicitly, as ci-watch already does.
- `github-build` points at a repository that no longer exists
  (`git ls-remote github-build` -> `Repository not found`, 2026-12-26).
  The remote and its 2 tracking refs (`github-build/fix/v1-full-repair`,
  `github-build/jarvis-v1-rebuild`) are dead weight and a confusion
  hazard: the name looks like a live build channel. Removal candidate
  number one on the cleanup list; not removed in this check.
- No URL embeds a credential. GitHub auth goes through the
  `gh auth git-credential` helper for github.com and gist.github.com.
  No `url.*.insteadOf` rewrites. No `.gitmodules`, no submodules.

## Refspecs and push safety

- Every remote fetch refspec maps branches only
  (`+refs/heads/*:refs/remotes/<name>/*`). No remote sets a push
  refspec, `mirror`, or `tagOpt`; `push.default` is unset (git
  `simple`). Nothing pushes implicitly beyond the named branch.
- The tag hazard from `docs/TAG-CHECK-20261226.md` stands: local tag
  `v0.4.6-recovered` matches the `v*` workflow triggers, so
  never push --tags to `github-public`; sync pushes name the branch
  ref explicitly.
- `fetch.prune unset` (globally and per remote): deleted upstream
  branches leave stale tracking refs behind. Measured consequence
  below. Setting `fetch.prune=true` is a shared-config change for the
  sync owner to make deliberately, not in this read-only check.

## Public repo vs local tracking refs

- `github-public` HEAD is `main` at `54aae08a` (2026-12-26
  `git ls-remote`); local `github-public/main` already matches it, so
  the sync owner's view is current. Public repo has 15 heads
  (main, 3 winrunner, 1 fix, 10 dependabot) and zero tags.
- Local remote-tracking refs total 68: origin 50, github-public 16,
  github-build 2. Against the live public head list, 3 local
  github-public tracking refs are stale (their upstream branches are
  gone: two superseded dependabot branches and the merged
  pytest-timeout branch) and 2 live public branches are not fetched
  locally yet. That drift is the `fetch.prune unset` cost; it does not
  affect `main`.
- Only `origin/HEAD` exists as a remote HEAD symref
  (-> `origin/jarvis-s3`); `github-public/HEAD` is not set locally.
  Harmless while sync names `main` explicitly.
- Of 2551 local branches only 5 have an upstream: `jarvis-s3`
  tracking `origin/jarvis-s3`, and 4 old `sync/*-public` snapshot
  branches tracking `github-public/main`, each 277-301 commits behind.
  Local batch branches do not push individually; upstream is not a
  liveness signal (same conclusion as the branch check).

## Cleanup list (for Hughes approval, rule 10)

1. Remove dead remote `github-build` and its 2 tracking refs.
2. Prune the 3 stale `github-public/*` tracking refs; consider
   `fetch.prune=true` so this stops accumulating.
3. The 4 behind `sync/*-public` branches and `origin`'s 50 tracking
   refs belong to the branch/worktree cleanup already registered;
   no separate remote action.

Nothing above was executed in this check.
