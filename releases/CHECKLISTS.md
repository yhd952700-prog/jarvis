# 发布前 12 项验收（全过才发布）

1. [ ] clean tree on the single mainline branch; version == commit == tag
2. [ ] full test suite green (deterministic failures = 0)
3. [ ] backup + verify + restore drill passes on a copy of real-shaped data
4. [ ] migration registry: every shipped migration registered, destructive ones carry Hughes authorization
5. [ ] compat matrix updated for plugin/Connector/Provider/DB/API/config/credential/signing with evidence
6. [ ] program/data separation: installer never overwrites user data dir
7. [ ] upgrade path from previous release tested end-to-end (not just fresh install)
8. [ ] failure recovery tested: interrupted upgrade restores or forward-fixes
9. [ ] package SHA256 recorded; signature verified or unsigned stated plainly
10. [ ] no plaintext credentials in package, logs, or release record
11. [ ] desktop + mobile click-through acceptance in the user's real state
12. [ ] release record complete (this module) and eight-piece set present

# 发布八件套

1. [ ] installer/package artifact
2. [ ] SHA256SUMS for every artifact
3. [ ] release record (RECORD.json: version/commit/changes/deps/schema/api/compat/build time/sha256/tests)
4. [ ] changelog / release notes
5. [ ] compat matrix snapshot
6. [ ] migration list for this version (from migration_registry)
7. [ ] backup-restore drill report
8. [ ] acceptance checklist result (12 items, each pass/fail with evidence)
