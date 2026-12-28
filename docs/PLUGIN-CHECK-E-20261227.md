# PLUGIN-CHECK-E 20261227

Scope: plugin residual e -- the `src/common/plugin_value.py` sole
authority itself. Plugin a/b/c/d and activation a/b judged surfaces
not redone; probe first in a temp directory, all proved.

True defects fixed:
1. Evil subclass hooks forged identity: str `strip()` forged a
   secret-shaped label/plugin id, scope `strip()/upper()` forged
   L7, evil list iteration forged a capability, evil dict `get()`
   forged tools/vault_ref rows. Now exact types everywhere.
2. Secret-shaped label/id/capability/tool description accepted and
   rode to registry/frontend. Now refused/cleaned via
   `redaction.contains_secret`; text also refuses bidi/surrogate.
3. Metadata/compatibility dict was a shallow copy: secret keys and
   values persisted to the registry index, a self-referential dict
   crashed the JSON save. Now bounded `judged_jsonable` clean
   (secret keys/values dropped, cycles neutral).
4. Activation/translate results read via getattr: a property hook
   faked ACTIVE / secret source text, an evil-eq enum value faked
   "active". Now stored fields only (instance __dict__ or plain
   class attribute, descriptors never run), exact enum value.
5. Plugin-list plan accepted evil dict/list/int subclasses. Now
   exact dict/list/int.

Verification: guards `tests/test_plugin_check_e_guards.py` red 4 ->
green 4; narrow regression plugin a/b/c/d/e + activation a/b
31 passed (`--noconftest`, high load labelled, sidecar sparse
checkout added; terminal state by CI); ruff F,E9 clean; tests zero
deletion. Stock bad rows read-cleaned only, not rewritten/deleted
(Hughes approved deletion needs backup+list+CI-green round).
Unverified: CI terminal, full conftest, resident old tree,
Windows real machine, real plugin accounts.
