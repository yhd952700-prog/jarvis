# Worktree recycle check 2026-12-26

Read-only audit at integration `f8e868845` (2026-12-26 ~10:48 PST),
host disk 27G avail / 83% used, load ~10. No worktree was deleted in
this slice; this register is the evidence list for a later recycle
batch. Branches are always retained when a tree is removed, so
removing a B tree loses no commit.

Method: `git worktree list --porcelain` (262 registered) x
`git branch --merged integration/jarvis-2.0` x per-tree
`git status --porcelain --untracked-files=normal` (dirty count
includes untracked) x dispatch-guard active claims snapshot;
detached clean heads re-checked with `merge-base --is-ancestor`
against the audit integration head (18 detached ancestors moved
from clean-unmerged to recycle-ready; `wt-ci-e402-20261226` is a
sync snapshot, counted under C).

## Counts

- total registered: 262
- A-retain-active-claim: 4
- A-retain-main-resident: 2
- B-recycle-ready-merged-clean: 237
- C-sync-snapshot-retain-ci: 10
- D-clean-unmerged: 6
- E-dirty-merged: 3

## Recycle rules (binding for the execution batch)

1. B only: HEAD ancestor of integration AND dirty=0 at removal
   time (re-check both per tree immediately before removal; a
   tree that gained a claim or dirt since this audit is skipped).
2. Never remove A (active claim / integration main / resident),
   C (sync snapshots until ci-watch confirms CI terminal + new
   sync green, ci-sync last), D (clean but not ancestor: cherry
   equivalence check first), or E (dirty: extract or archive
   diff first).
3. `git worktree remove` without `--force`; failure = skip and
   record, never force. Branch retained in all cases.
4. Re-count and report disk before/after; exports,
   browser_downloads and trade assets are out of scope.

## A retain: active claim at audit time (4)

- `YHD-beauty5-batch27b-20261226` | (detached) | f8e868845 | dirty=0
- `YHD-ci-sync-20261226` | sync/backlog-20261226 | 2665d2c4d | dirty=0
- `YHD-dual327-a-20261226` | dual327-a-20261226 | 7f32b3c2f | dirty=24 [ M .github/workflows/dual-engine-contract.yml;  M compliance/DUAL-ENGINE-SBOM.json;  M docs/compliance/FIVE-UPSTREAM-COM]
- `YHD-limit-sweep-20261226` | backend/limit-sweep-20261226 | e67e56aea | dirty=0

## A retain: integration main / resident (2)

- `YHD-resident-obs-20261223` | fix/resident-gateway-supervised-20261223 | fc32644c8 | dirty=0
- `recovery/YHD-fwire-merge` | integration/jarvis-2.0 | f8e868845 | dirty=7288 [D  .clusterfuzzlite/Dockerfile; D  .clusterfuzzlite/build.sh; D  .contract-expiry.json]

## C retain: sync snapshots pending CI terminal (10)

- `YHD-beauty4-batch2-public-sync` | sync/beauty4-batch2-public | 64e10653f | dirty=0
- `YHD-beauty4-public-sync` | sync/beauty4-batch1-public | 0449c49ca | dirty=0
- `YHD-ci-fix56-public` | sync/ci-fix56-public-20261226 | 50011cb43 | dirty=0
- `YHD-ci-sync-51921715202` | ci/sync-51921715202 | 9548b52fa | dirty=0
- `YHD-codeql-public-sync-20261226` | sync/codeql-public-20261226 | 59d633201 | dirty=0
- `YHD-dep14-1-public-sync` | sync/dep14-1-public-20261226 | 50abc7fbe | dirty=0
- `YHD-gzip-public-sync` | sync/gzip-budget-public-20261226 | a1d9a1005 | dirty=0
- `YHD-product-specs-public-sync` | sync/product-specs-public | 6d3a80154 | dirty=0
- `wt-ci-e402-20261226` | sync-e402 | 79024b3b2 | dirty=0
- `wt-ci-remain-public` | sync/ci-remain-public | 5fbca8d13 | dirty=0

## D retain: clean, HEAD not ancestor of integration (6)

- `YHD-ci-gitleaks-fix-20261226` | ci/gitleaks-drift-20261226 | 3104526a8 | dirty=0
- `YHD-winrunner-20261221` | winrunner/20261221 | 0e12850a3 | dirty=0
- `recovery/YHD-corefusion4r-front` | corefusion4r/front-20261219 | 61d095420 | dirty=0
- `recovery/YHD-corefusion4r-ts` | corefusion4r/ts-runtime-20261219 | 40589187b | dirty=0
- `recovery/YHD-corefusion4r-voice` | corefusion4r/voice-20261219 | b6f0d5b79 | dirty=0
- `recovery/YHD-gov-fe-cascade` | governance/fe-cascade-20261219 | 2f01a6d28 | dirty=0

## E retain: dirty (HEAD ancestor, dirt is the only copy) (3)

- `YHD-ci-fixB-20261226` | ci/fixB-51955255380 | af5f4da91 | dirty=17 [ M frontend/src/workbench/locales/en.json;  M tests/test_deep_beauty1_guards.py;  M tests/test_deep_beauty6_guards.py]
- `YHD-ci-fixC-20261226` | ci/fixC-51955255380 | af5f4da91 | dirty=8 [ M installer/jarvis.iss;  M skills/web-perimeter-owasp-2025-audit/SKILL.md;  M skills/web-perimeter-owasp-2025-audit/ref]
- `recovery/YHD-s3-rebuild` | jarvis-v1-rebuild | df22c441e | dirty=4 [?? ad303c32f7f29ed8ec1547595175fc0aaba2ba1f; ?? cbb7301314241dd65b5897c22bf66be47c1faa81; ?? tests/test_dual_engine_reco]

## B recycle-ready: merged/ancestor and clean (237)

- `YHD-acp-core-20261226` | acp-core-20261226 | f739f4933 | dirty=0
- `YHD-agentdesktop-envelope-20261226` | agentdesktop-envelope-20261226 | 9d3378f80 | dirty=0
- `YHD-append-sweep-20261226` | backend/append-sweep-20261226 | 409fc6f1a | dirty=0
- `YHD-approval-binding-sweep-20261226` | approval-binding-sweep-20261226 | ae232d5e5 | dirty=0
- `YHD-approval-persist-next-20261226` | approval-persist-next-20261226 | 0c2a47ea3 | dirty=0
- `YHD-approval-sweep2-20261226` | approval-sweep2-20261226 | 922511378 | dirty=0
- `YHD-archive-sweep-20261226` | backend/archive-sweep-20261226 | 16c9240fd | dirty=0
- `YHD-audit-chain-next-20261226` | audit-chain-next-20261226 | c1c3d64d6 | dirty=0
- `YHD-auth-session-next-20261226` | auth-session-next-20261226 | 6077bd348 | dirty=0
- `YHD-auth-sweep2-20261226` | backend/auth-sweep2-20261226 | c6b0362ce | dirty=0
- `YHD-backup-restore-next-20261226` | backup-restore-next-20261226 | e78f4320c | dirty=0
- `YHD-beauty5-batch1-20261226` | beauty5-batch1-20261226 | 5c9d60d0e | dirty=0
- `YHD-beauty5-batch10-20261226` | ui/beauty5-batch10-20261226 | d6808d322 | dirty=0
- `YHD-beauty5-batch11-20261226` | ui/beauty5-batch11-20261226 | 72ecd8c34 | dirty=0
- `YHD-beauty5-batch12-20261226` | ui/beauty5-batch12-20261226 | c3e598f45 | dirty=0
- `YHD-beauty5-batch13-20261226` | ui/beauty5-batch13-20261226 | e874163ad | dirty=0
- `YHD-beauty5-batch14-20261226` | ui/beauty5-batch14-20261226 | cfa56caf3 | dirty=0
- `YHD-beauty5-batch15-20261226` | ui/beauty5-batch15-20261226 | 115c22b1c | dirty=0
- `YHD-beauty5-batch16-20261226` | ui/beauty5-batch16-20261226 | fa4b09017 | dirty=0
- `YHD-beauty5-batch17-20261226` | ui/beauty5-batch17-20261226 | 254abdc7c | dirty=0
- `YHD-beauty5-batch18-20261226` | beauty5-batch18-20261226 | ca6e71731 | dirty=0
- `YHD-beauty5-batch19-20261226` | beauty5-batch19-20261226 | 92845a2d8 | dirty=0
- `YHD-beauty5-batch2-20261226` | beauty5-batch2-20261226 | c6ea8e5d0 | dirty=0
- `YHD-beauty5-batch20-20261226` | beauty5-batch20-20261226 | b2605ce02 | dirty=0
- `YHD-beauty5-batch21-20261226` | beauty5-batch21-20261226 | 7f00e539f | dirty=0
- `YHD-beauty5-batch22-20261226` | beauty5-batch22-20261226 | f73d63499 | dirty=0
- `YHD-beauty5-batch23-20261226` | beauty5-batch23-20261226 | f654ae773 | dirty=0
- `YHD-beauty5-batch24-20261226` | (detached) | 682030583 | dirty=0
- `YHD-beauty5-batch25-20261226` | (detached) | e31489c11 | dirty=0
- `YHD-beauty5-batch26-20261226` | (detached) | b3fb13754 | dirty=0
- `YHD-beauty5-batch27-20261226` | beauty5-batch27-20261226 | b3fb13754 | dirty=0
- `YHD-beauty5-batch3-20261226` | beauty5-batch3-20261226 | cd36e3cae | dirty=0
- `YHD-beauty5-batch4-20261226` | beauty5-batch4-20261226 | 22028894e | dirty=0
- `YHD-beauty5-batch5-20261226` | beauty5-batch5-20261226 | f9556e2cc | dirty=0
- `YHD-beauty5-batch6-20261226` | beauty5-batch6-20261226 | f17c032c8 | dirty=0
- `YHD-beauty5-batch7-20261226` | beauty5-batch7-20261226 | 9fa45f3f4 | dirty=0
- `YHD-beauty5-batch8-20261226` | beauty5-batch8-20261226 | be36233ae | dirty=0
- `YHD-beauty5-batch9-20261226` | ui/beauty5-batch9-20261226 | 25c06e906 | dirty=0
- `YHD-bool-sweep-20261226` | backend/bool-sweep-20261226 | f8e868845 | dirty=0
- `YHD-boot-compare-20261226` | (detached) | 6d642f0a8 | dirty=0
- `YHD-boot-v2-20261226` | (detached) | 4bc578980 | dirty=0
- `YHD-boot-v3-20261226` | backend/boot-v3-20261226 | b1d911ce3 | dirty=0
- `YHD-boot-v4-20261226` | (detached) | 8d0d32abc | dirty=0
- `YHD-boot-v5-20261226` | (detached) | 1e62b72de | dirty=0
- `YHD-bot-lifecycle-20261226` | bot-lifecycle-20261226 | 58521ba94 | dirty=0
- `YHD-bot-pause-third-20261226` | bot-pause-third-20261226 | 167f28482 | dirty=0
- `YHD-browser-next-20261226` | (detached) | 51561015e | dirty=0
- `YHD-browser-small-20261226` | browser-small-pieces-20261226 | fce34a260 | dirty=0
- `YHD-browser-space-20261226` | browser-space-20261226 | eeac27793 | dirty=0
- `YHD-browser-sweep2-20261226` | backend/browser-sweep2-20261226 | d86eb1dd5 | dirty=0
- `YHD-cache-sweep-20261226` | cache-sweep-20261226 | f5517fbdf | dirty=0
- `YHD-cache-sweep2-20261226` | backend/cache-sweep2-20261226 | 39310254c | dirty=0
- `YHD-calendar-next-20261226` | calendar-next-20261226 | 97020c0ad | dirty=0
- `YHD-calendar-sweep2-20261226` | backend/calendar-sweep2-20261226 | 97d4bbc3d | dirty=0
- `YHD-capability-gap-20261226` | capability-gap-20261226 | 9328fe9a2 | dirty=0
- `YHD-channels-sweep-20261226` | channels-sweep-20261226 | 15bf1cca6 | dirty=0
- `YHD-channels-sweep2-20261226` | backend/channels-sweep2-20261226 | debd768e5 | dirty=0
- `YHD-ci-51921715202-20261226` | ci/fix-51921715202-20261226 | 4be70ce27 | dirty=0
- `YHD-ci-bandit-audit-20261226` | ci-bandit-audit-20261226 | bfc091fa5 | dirty=0
- `YHD-ci-fix-51955255380` | ci/fix2-verify | bc1eee90e | dirty=0
- `YHD-ci-fix56-20261226` | ci/fix-shard56-20261226 | bd7c24a9c | dirty=0
- `YHD-ci-fixA-20261226` | ci/fixA-51955255380 | af5f4da91 | dirty=0
- `YHD-ci-frontend-semgrep-20261226` | ci/frontend-semgrep-51955255380 | 5fbf20877 | dirty=0
- `YHD-ci-guardrails-full-20261226` | ci/guardrails-full-20261226 | bc30c6aac | dirty=0
- `YHD-ci-linting-full-20261226` | ci-linting-full-20261226 | f2ccc82cb | dirty=0
- `YHD-ci-observability-p0-20261226` | ci/observability-p0-20261226 | a25f9d5a8 | dirty=0
- `YHD-ci-queue-fix-20261226` | ci/queue-fix-20261226 | 9017051e1 | dirty=0
- `YHD-ci-remaining-tests-20261226` | ci-remaining-tests-20261226 | f918c016e | dirty=0
- `YHD-ci-repair-beauty-fe-20261226` | ci-repair-beauty-fe-20261226 | a92b393b0 | dirty=0
- `YHD-ci-sbom-license-20261226` | ci-sbom-license-20261226 | 3da346891 | dirty=0
- `YHD-ci-security-full-20261226` | ci/security-full-20261226 | 23d14e519 | dirty=0
- `YHD-ci-skill-misc-20261226` | (detached) | 7a116643a | dirty=0
- `YHD-ci-visual-baseline-20261226` | ci-visual-baseline-20261226 | 77f658409 | dirty=0
- `YHD-ci-windows-sbom-20261226` | ci/windows-sbom-20261226 | 0ec3bd31c | dirty=0
- `YHD-ci2-backend-20261226` | ci/fix2-backend | 1b4b9e25e | dirty=0
- `YHD-ci2-frontend-20261226` | ci/fix2-frontend | 50ad935f5 | dirty=0
- `YHD-ci3-misc-20261226` | ci/fix3-misc | a2483ba6c | dirty=0
- `YHD-ci3-viewer-20261226` | ci/fix3-viewer | 2a8027d8d | dirty=0
- `YHD-ci519217-fix-20261226` | fix/ci519217-guards-20261226 | 4be70ce27 | dirty=0
- `YHD-close-reopen-sweep-20261226` | close-reopen-sweep-20261226 | e90e211d5 | dirty=0
- `YHD-close-reopen2-20261226` | close-reopen2-20261226 | 457aa2c0b | dirty=0
- `YHD-codeql-3low-20261226` | security/codeql-3low-20261226 | 329b96792 | dirty=0
- `YHD-codeql-barrier-20261226` | security/codeql-barrier-20261226 | fafba09c5 | dirty=0
- `YHD-codeql-clear-pilot-20261226` | codeql-clear-pilot-20261226 | d7109652c | dirty=0
- `YHD-codeql-model-20261226` | security/codeql-model-20261226 | 871f38cf1 | dirty=0
- `YHD-codeql-path-pilot-20261226` | security/codeql-path-pilot-20261226 | 2117600a0 | dirty=0
- `YHD-codeql-path-weights-20261226` | codeql-path-weights-20261226 | 3c32aa232 | dirty=0
- `YHD-codeql-small53-20261226` | security/codeql-small53-20261226 | 1e1a18328 | dirty=0
- `YHD-codeql-stack-pilot-20261226` | codeql-stack-pilot-20261226 | 9db88a911 | dirty=0
- `YHD-computer-next-20261226` | computer-next-20261226 | 9578db6b8 | dirty=0
- `YHD-connect-apps-next-20261226` | connect-apps-next-20261226 | dc91a47b0 | dirty=0
- `YHD-cost-anomaly-small-20261226` | cost-anomaly-small-20261226 | 94f5daafe | dirty=0
- `YHD-count-sweep-20261226` | count-sweep-20261226 | f9cf58054 | dirty=0
- `YHD-dedup-sweep-20261226` | backend/dedup-sweep-20261226 | 9b581d17c | dirty=0
- `YHD-delete-sweep-20261226` | backend/delete-sweep-20261226 | c6db312d2 | dirty=0
- `YHD-dep14-1-20261226` | dep/14-1-align-20261226 | e138fa1b6 | dirty=0
- `YHD-dual309-bc-20261226` | dual309-bc-20261226 | 465a2649a | dirty=0
- `YHD-dual310-20261226` | dual310-reselect-20261226 | 3dabd4444 | dirty=0
- `YHD-dual310-bc-20261226` | dual310-bc-20261226 | 24703c68c | dirty=0
- `YHD-dual311-a-20261226` | dual311-a-20261226 | c186e284e | dirty=0
- `YHD-dual311-bc-20261226` | dual311-bc-20261226 | f066152fc | dirty=0
- `YHD-dual312-a-20261226` | dual312-a-20261226 | 7c38ca559 | dirty=0
- `YHD-dual312-bc-20261226` | dual312-bc-20261226 | 40a3cb53a | dirty=0
- `YHD-dual313-a-20261226` | dual313-a-20261226 | 8d3b93cb5 | dirty=0
- `YHD-dual313-bc-20261226` | dual313-bc-20261226 | a62ac014d | dirty=0
- `YHD-dual314-a-20261226` | dual314-a-20261226 | b4d1a7881 | dirty=0
- `YHD-dual314-bc-20261226` | dual314-bc-20261226 | 947eb7f66 | dirty=0
- `YHD-dual315-a-20261226` | dual315-a-20261226 | 09752b3ed | dirty=0
- `YHD-dual315-bc-20261226` | dual315-bc-20261226 | cc6d084a0 | dirty=0
- `YHD-dual316-a-20261226` | dual316-a-20261226 | 1e49d999b | dirty=0
- `YHD-dual316-bc-20261226` | dual316-bc-20261226 | cafd0bffe | dirty=0
- `YHD-dual317-a-20261226` | dual317-a-20261226 | 4d6c8135a | dirty=0
- `YHD-dual317-bc-20261226` | dual317-bc-20261226 | b1ceb2ec8 | dirty=0
- `YHD-dual318-a-20261226` | dual318-a-20261226 | f52544e8f | dirty=0
- `YHD-dual318-bc-20261226` | dual318-bc-20261226 | e31d91d4b | dirty=0
- `YHD-dual319-a-20261226` | dual319-a-20261226 | 58cfa9cd2 | dirty=0
- `YHD-dual319-bc-20261226` | dual319-bc-20261226 | 74f742235 | dirty=0
- `YHD-dual320-a-20261226` | dual320-a-20261226 | cce2d1841 | dirty=0
- `YHD-dual320-bc-20261226` | dual320-bc-20261226 | e4c5b761b | dirty=0
- `YHD-dual321-a-20261226` | dual321-a-20261226 | adfe0ba7c | dirty=0
- `YHD-dual321-bc-20261226` | dual321-bc | 0be7d6eb0 | dirty=0
- `YHD-dual322-a-20261226` | dual322-a | 0f4c1e3f8 | dirty=0
- `YHD-dual322-bc-20261226` | dual322-bc | cfd00b6cb | dirty=0
- `YHD-dual323-a-20261226` | dual323-a-20261226 | 24698b2d7 | dirty=0
- `YHD-dual323-bc-20261226` | dual323-bc-20261226 | 94f76828b | dirty=0
- `YHD-dual324-a-20261226` | (detached) | 77a441fc3 | dirty=0
- `YHD-dual324-bc-20261226` | dual324-bc-20261226 | ff11a738d | dirty=0
- `YHD-dual325-a-20261226` | (detached) | 3a79745f3 | dirty=0
- `YHD-dual325-bc-20261226` | dual325-bc-20261226 | 3b2a1963a | dirty=0
- `YHD-dual326-a-20261226` | dual326-a-20261226 | 9af4e1527 | dirty=0
- `YHD-dual326-bc-20261226` | dual326-bc-20261226 | 7f32b3c2f | dirty=0
- `YHD-duration-sweep-20261226` | backend/duration-sweep-20261226 | a1ee4a7f6 | dirty=0
- `YHD-email-next-20261226` | email-next-20261226 | a2e758bc4 | dirty=0
- `YHD-email-sweep2-20261226` | backend/email-sweep2-20261226 | d92b38095 | dirty=0
- `YHD-encoding-sweep-20261226` | (detached) | 83a9d7261 | dirty=0
- `YHD-encoding-sweep2-20261226` | encoding-sweep2-20261226 | 52dead6b4 | dirty=0
- `YHD-expiry-sweep-20261226` | backend/expiry-sweep-20261226 | b7c6a8f15 | dirty=0
- `YHD-expiry-sweep2-20261226` | backend/expiry-sweep2-20261226 | f54aa770f | dirty=0
- `YHD-files-next-20261226` | files-next-20261226 | bb55a0643 | dirty=0
- `YHD-files-sweep2-20261226` | backend/files-sweep2-20261226 | 9369e6a14 | dirty=0
- `YHD-filter-sweep-20261226` | backend/filter-sweep-20261226 | f8e868845 | dirty=0
- `YHD-golden-gate-20261226` | golden-gate-wiring-20261226 | 0e97cd176 | dirty=0
- `YHD-gzip-budget-20261226` | fix/gzip-budget-20261226 | fa62e0c84 | dirty=0
- `YHD-header-sweep-20261226` | (detached) | 030eae655 | dirty=0
- `YHD-hermes-classifier-a-20261226` | hermes-classifier-a-20261226 | 964fa1879 | dirty=0
- `YHD-hermes-recovery-b1-20261226` | hermes-recovery-b1-20261226 | 6de7443fd | dirty=0
- `YHD-hermes-recovery-b2-20261226` | hermes-recovery-b2-20261226 | bce76b23d | dirty=0
- `YHD-hermes-recovery-b3-20261226` | hermes-recovery-b3-20261226 | 5d0b2e664 | dirty=0
- `YHD-hermes-recovery-b4-20261226` | hermes-recovery-b4-20261226 | 501bd4d06 | dirty=0
- `YHD-hkuds-audit-20261226` | audit/hkuds-20261226 | 7d0516628 | dirty=0
- `YHD-hotmanifest-doc-20261226` | fix/hotmanifest-doc-20261226 | 97346dfa1 | dirty=0
- `YHD-idempotent-sweep-20261226` | idempotent-sweep-20261226 | 9ab1402f7 | dirty=0
- `YHD-idempotent-sweep2-20261226` | idempotent-sweep2-20261226 | df24b764c | dirty=0
- `YHD-idempotent-sweep3-20261226` | idempotent-sweep3-20261226 | 5b4efdd16 | dirty=0
- `YHD-idempotent-sweep4-20261226` | backend/idempotent-sweep4-20261226 | bfc091fa5 | dirty=0
- `YHD-idempotent-sweep5-20261226` | backend/idempotent-sweep5-20261226 | 2e5016198 | dirty=0
- `YHD-interface-stock38-20261226` | interface-stock38-20261226 | 493e8f46e | dirty=0
- `YHD-jcode-cleanup-next-20261226` | jcode-cleanup-next-20261226 | 0f89449c2 | dirty=0
- `YHD-knowledge-base-next-20261226` | knowledge-base-next-20261226 | 3e1241dfa | dirty=0
- `YHD-knowledge-sweep2-20261226` | backend/knowledge-sweep2-20261226 | 6ef080db8 | dirty=0
- `YHD-lifespan-restart-next-20261226` | lifespan-restart-next-20261226 | af5f4da91 | dirty=0
- `YHD-mcp-claim-cas-20261226` | fix/mcp-claim-cas-20261226 | 74b8ca878 | dirty=0
- `YHD-mcp-idempotent-20261226` | (detached) | fb02c7c3e | dirty=0
- `YHD-mcp-sweep2-20261226` | backend/mcp-sweep2-20261226 | d829eb9f0 | dirty=0
- `YHD-mcp-sweep3-20261226` | backend/mcp-sweep3-20261226 | c2aeb14a9 | dirty=0
- `YHD-mem0-letta-audit-20261226` | (detached) | 7c3ae9adf | dirty=0
- `YHD-memory-sweep2-20261226` | backend/memory-sweep2-20261226 | 9535f6cc6 | dirty=0
- `YHD-memory-system-next-20261226` | memory-system-next-20261226 | 830245f2d | dirty=0
- `YHD-messaging-next-20261226` | messaging-next-20261226 | 078eba122 | dirty=0
- `YHD-model-hub-next-20261226` | model-hub-next-20261226 | a148fd68b | dirty=0
- `YHD-money-sweep-20261226` | backend/money-sweep-20261226 | 7f76521d7 | dirty=0
- `YHD-oldapi-r1b-cap-20261226` | api/oldapi-r1b-cap-delete-20261226 | 88e162c4c | dirty=0
- `YHD-openclaw-model-c-20261226` | openclaw-model-c-20261226 | d856949a2 | dirty=0
- `YHD-openclaw-payload-a-20261226` | openclaw-payload-a-20261226 | 4165077e4 | dirty=0
- `YHD-openclaw-tool-impl-20261226` | openclaw-tool-impl-20261226 | 94d36ded0 | dirty=0
- `YHD-oss-replacement-20261226` | oss-replacement-20261226 | b36f750ac | dirty=0
- `YHD-page-sweep-20261226` | backend/page-sweep-20261226 | 473e2e03e | dirty=0
- `YHD-paperclip-drain-20261226` | paperclip-drain-20261226 | a5e1decb4 | dirty=0
- `YHD-paperclip-goal-20261226` | paperclip-goal-claim-20261226 | 6fd5f2dac | dirty=0
- `YHD-paperclip-heartbeat-20261226` | paperclip-heartbeat-20261226 | f0b6cd7d9 | dirty=0
- `YHD-paperclip-watchdog-20261226` | paperclip-watchdog-b-20261226 | c625867f1 | dirty=0
- `YHD-particle-boot-preview-20261226` | (detached) | 37e8faac8 | dirty=0
- `YHD-path-quote-sweep-20261226` | backend/path-quote-sweep-20261226 | cbef80ff4 | dirty=0
- `YHD-permission-centre-next-20261226` | permission-centre-next-20261226 | 4b43d39e6 | dirty=0
- `YHD-pool-sweep-20261226` | backend/pool-sweep-20261226 | 2422a3fbc | dirty=0
- `YHD-prepush-verify-20261226` | ci/prepush-verify-20261226 | e1ee3a7be | dirty=0
- `YHD-principal-normalize-sweep-20261226` | principal-normalize-sweep-20261226 | b51b7d568 | dirty=0
- `YHD-principal-sweep2-20261226` | principal-sweep2-20261226 | b5d13539a | dirty=0
- `YHD-principal-sweep3-20261226` | backend/principal-sweep3-20261226 | 17dbeb4cc | dirty=0
- `YHD-product-three-20261226` | ui/product-three-20261226 | cf57660d5 | dirty=0
- `YHD-query-sweep-20261226` | (detached) | 3624e92b3 | dirty=0
- `YHD-rakazo-nopoll-20261226` | rakazo-nopoll-20261226 | 8bb6a0ce0 | dirty=0
- `YHD-ratelimit-sweep-20261226` | backend/ratelimit-sweep-20261226 | 86c6e9748 | dirty=0
- `YHD-ratio-sweep-20261226` | backend/ratio-sweep-20261226 | 3f0341121 | dirty=0
- `YHD-redirect-sweep-20261226` | redirect-sweep-20261226 | 8c7561b5a | dirty=0
- `YHD-rename-sweep-20261226` | backend/rename-sweep-20261226 | 398db8c6d | dirty=0
- `YHD-retry-sweep-20261226` | backend/retry-sweep-20261226 | cda16504a | dirty=0
- `YHD-rmw-sweep-20261226` | rmw-sweep-20261226 | 1c3e1f551 | dirty=0
- `YHD-rmw-sweep2-20261226` | backend/rmw-sweep2-20261226 | 709d04f89 | dirty=0
- `YHD-sbom-generator-fix-20261226` | sbom-generator-fix-20261226 | 980c8bce3 | dirty=0
- `YHD-scancode-ci-20261226` | security/scancode-ci-shard-20261226 | dfd8fdc3e | dirty=0
- `YHD-scancode-gate-20261226` | audit/scancode-all-tracked-20261226 | eb4395892 | dirty=0
- `YHD-scheduler-next-20261226` | scheduler-next-20261226 | 52eaae17d | dirty=0
- `YHD-scorecard-pinned9-20261226` | security/scorecard-pinned9-20261226 | 4f8eb1cff | dirty=0
- `YHD-sec3-residual-20261226` | security/three-residual-20261226 | 4f5981c49 | dirty=0
- `YHD-secrets-vault-next-20261226` | secrets-vault-next-20261226 | 4c921b52b | dirty=0
- `YHD-shadow-principal-migrate-20261226` | shadow-principal-migrate-20261226 | 04972aefd | dirty=0
- `YHD-size-sweep-20261226` | backend/size-sweep-20261226 | f62a7f420 | dirty=0
- `YHD-skills-sweep2-20261226` | skills-sweep2-20261226 | 3cfb2baef | dirty=0
- `YHD-skills-tools-next-20261226` | skills-tools-next-20261226 | c275b413b | dirty=0
- `YHD-skillspector-c-20261226` | security/skillspector-c-20261226 | 971e18742 | dirty=0
- `YHD-skillspector-sweep-20261226` | skillspector-sweep-wiring-20261226 | 224d7ecd9 | dirty=0
- `YHD-smat-watch-20261226` | smat-watch-20261226 | 17fa3b627 | dirty=0
- `YHD-sort-sweep-20261226` | sort-sweep-20261226 | c1670586c | dirty=0
- `YHD-space-isolation-next-20261226` | space-isolation-next-20261226 | ff1e91a21 | dirty=0
- `YHD-stale-claims-20261226` | (detached) | d6a0aa8ce | dirty=0
- `YHD-state-sweep-20261226` | backend/state-sweep-20261226 | 0339aaf4f | dirty=0
- `YHD-takeover-gate-20261226` | takeover-gate-20261226 | 69a33f432 | dirty=0
- `YHD-task-ledger-next-20261226` | task-ledger-next-20261226 | 5fba902d1 | dirty=0
- `YHD-teach-keyboard-next-20261226` | teach-keyboard-next-20261226 | 7a6e2926b | dirty=0
- `YHD-timeout-sweep-20261226` | backend/timeout-sweep-20261226 | 358d44438 | dirty=0
- `YHD-timeout-sweep2-20261226` | backend/timeout-sweep2-20261226 | bc1eee90e | dirty=0
- `YHD-tz-sweep-20261226` | tz-sweep-20261226 | bf75d1969 | dirty=0
- `YHD-upload-capped-sweep-20261226` | upload-capped-sweep-20261226 | 3065c0093 | dirty=0
- `YHD-upload-sweep2-20261226` | upload-sweep2-20261226 | 5f182b128 | dirty=0
- `YHD-url-sweep-20261226` | backend/url-sweep-20261226 | d3f9295a3 | dirty=0
- `YHD-usage-cost-next-20261226` | usage-cost-next-20261226 | 583bf1302 | dirty=0
- `YHD-uvlock-drift-20261226` | uvlock-drift-20261226 | f6a1962b8 | dirty=0
- `YHD-vault-sweep2-20261226` | backend/vault-sweep2-20261226 | 0981348bf | dirty=0
- `YHD-viewer-write-sweep-20261226` | backend/viewer-write-sweep-20261226 | 39bb5b152 | dirty=0
- `YHD-viewer-write2-20261226` | backend/viewer-write2-20261226 | 384f47334 | dirty=0
- `YHD-voice-next-20261226` | voice-next-20261226 | 4faa6f01c | dirty=0
- `YHD-zizmor-artipacked-20261226` | security/zizmor-artipacked-20261226 | 11e2e6651 | dirty=0
- `YHD-zizmor-cache-20261226` | security/zizmor-cache-20261226 | e7ac9fe7e | dirty=0
- `wt-ci-remain-20261226` | ci/remain-red-20261226 | b94ca548c | dirty=0
- `wt-health-slow-20261226` | fix/health-slow-20261226 | 7c853ac99 | dirty=0
- `wt-roster-fix-20261226` | fix/roster-empty-20261226 | 66a283684 | dirty=0

## Honest limits

- Snapshot only: integration and claims moved during the audit
  (integration already past the audit head at write time); counts
  are audit-time evidence, not live state.
- Per-tree disk size not measured (host load); freed space is
  proven only by before/after df in the execution batch.
- B proves commit ancestry + clean tree, not that evidence files
  outside git (screenshots, journals in the programme dir) are
  unneeded; those live outside the trees and are untouched.
