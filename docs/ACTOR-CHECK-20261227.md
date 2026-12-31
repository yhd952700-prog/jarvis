# Actor check 2026-12-27

Residual actor surfaces beyond principal a/b/c (key_limits actor,
skill approver, observe principal, world metadata actor, approval
actor, normalization). Probe-first; sole authority
`src/common/actor_value.py` delegating `shell_value` token judgement.

True defects fixed:
1. `protected_paths.check_write_blocked`: an object whose `__str__`
   returns "human" bypassed the sensitive-path block; container
   actor rode raw into audit. Now only a real "human" string
   bypasses (`actor_is_human`), audit actor judged or "ai".
   `note_write` same audit judgement.
2. `WorldInterface(actor=...)`: garbage actor error echoed the
   value repr (secret). Now exact human/autonomous via
   `world_actor_or_none`, neutral error, no echo.
3. Dual-engine gate: container actor passed identity check and
   was allowed; unhashable space_id crashed; unknown-space detail
   echoed garbage. Now company/space/bot/actor judged identity
   tokens, garbage denied `missing_identity`, no echo, payload
   identity compare judged.
4. Usage grouping `_encode_events`: container actor/model/session/
   correlation str()-ified, secret repr rode candidate names.
   Now judged identity text, garbage reads empty.

Guard `tests/test_actor_check_20261227.py` red 4 -> green 4.
Stock bad rows cleaned on read only, never rewritten/deleted
(Hughes approved deletion needs backup+list+CI-green round).
Unverified: CI terminal, full conftest, resident old tree,
Windows real machine, real accounts/sidecar.
