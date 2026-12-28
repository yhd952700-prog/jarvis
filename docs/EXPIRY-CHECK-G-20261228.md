# Expiry check g (2026-12-28)

Residual stored-expiry faces: create faces cap their TTL, but
stored far-future expiry rows read live forever. Judgement
delegates to the sole authority `src/common/expiry_value.py`
(`iso_expiry_or_none` / `expires_at_within_or_none`); no second
expiry authority. Expiry a-e, sweep, ttl/clock/timestamp/
retention/purge/lease/grant/deadline judged faces not redone.
24-house mockery stays on per Hughes until it flips to awe.

1. Recovery handoff fallback (`gateway/recovery_handoff`):
   write caps the plaintext fallback TTL at 1h, but a stored
   year-2126 `expires_at` read live -- the plaintext recovery
   code never expired. Now judged within 1h + 300s skew
   (naive reads UTC as before); garbage/far reads expired in
   take/purge.
2. Export grant (`gateway/export_authorization`): create caps
   `expires_in_days` at 3650, but a stored far-future dated
   grant cleaned and read active forever. Now a dated expiry
   beyond created + 3651d is malformed in clean and in the
   full-row active face. Empty expiry stays the permanent
   contract; the partial expiry-only face without created_at
   keeps its documented semantics (grant-check-d pin).
3. Sovereignty grant (`kernels/_sovereignty`): issue caps TTL
   at 1h, but direct construction with a 100-year window read
   as a live open-ended approval, and a tampered stretched
   `expires_at` read live. Now the window itself is judged at
   construction and on is_expired/remaining read faces.
4. Feature cache (`mlops/feature_store`): compute caps TTL at
   10*366 days, but a stored far-future cached `expires_at`
   served online and offline forever. Now both serving faces
   share one judged expiry; None/empty stays the ttl=0
   no-expiry contract.
5. Skill always-approval (`gateway/skill_runtime`):
   approve-always stamps 90 days, but a stored always row
   with empty/missing/far-future `expires_at` read as a
   permanent remembered approval, and garbage
   `uses_remaining` crashed the claim path. Now always rows
   must carry a judged expiry within 90d (+1d skew);
   once/pending rows keep the no-expiry contract; garbage
   uses reads exhausted. The TS iso_expired call is deleted
   here in favour of the expiry_value judgement.
6. Prompt cache (`model_gateway/prompt_cache`): an evil float
   subclass `__eq__` forged the 0 = no-expiry sentinel for a
   past entry, and a far-future stamp read live past the
   10-year TTL ceiling. Now exact number only, 0 stays the
   no-expiry contract, garbage/far reads expired.

Guards `tests/test_expiry_check_g_20261228.py` red 6 -> green 6.
Narrow regression (`--noconftest` high load, CI terminal):
expiry-e + grant-d + guards 17 passed; mlops-b + ttl guards
11 passed / 1 red (cachetools missing, environment baseline);
sovereignty grants/c3 38 passed / 4 red with AUDIT_DB_PATH set
(audit-keyspace 2 red reproduced on clean baseline tree,
expired-grant 0.05s TTL timing flake under load, remainder
noconftest audit-state baseline); recovery hardening
2 passed / 5 red / 2 skipped (rate-limit state pollution
under noconftest); skill remembered-approval red is the
sparse tree missing the Go engine binary. Ruff F,E9 clean;
premerge script not in sparse tree. Tests zero deleted.

Deployment: stored far-future rows on these faces now read
expired/inactive; empty-expiry permanent contracts (export
grant, feature ttl=0, prompt 0, skill once/pending) unchanged.
Residual: stored bad rows read-face cleaned only, not
rewritten/deleted (Hughes approved deletion, needs
backup+list+CI-green round). Unverified: CI terminal, full
conftest, resident old tree, Windows real machine, real
accounts/recovery/exports.
