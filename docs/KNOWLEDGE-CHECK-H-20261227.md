# KNOWLEDGE-CHECK-H 2026-12-27

Scope: knowledge residual exact/secret/unbounded shapes in the sole
authority `src/common/knowledge_value.py`; a-g judged faces not
redone. Probe temp-only, all hit before fix. Stock bad rows not
rewritten/deleted.

## Defects fixed
1. CGJ / variation-selector suffixes split one visual identity into
   shadow identities; legitimate ZWNJ/ZWJ (names, family emoji)
   were rejected. Now CGJ rejected everywhere, VS rejected in
   labels/identities (kept in body text), ZWNJ/ZWJ allowed.
2. Zero tag cap/chars fabricated tags/empty tags; duplicate tags
   and owners rode. Now zero reads empty, dedupe preserved order.
3. Roster defaults were unjudged: secret default entries rode and
   a bare-string default exploded into characters. Default judged
   exactly like a live roster; default None still fail-closed.
4. `judged_store_copy` was shallow: callers mutated nested
   registry rows and secret values rode out. Now deep plain copy
   under metadata budgets, sensitive keys/secret values dropped.
5. Version meta fields unbounded (5000-char hash/mime/note) and
   garbage/future `created_at` rode. Now bounded fields and real
   past ISO timestamps only.
6. Garbage/negative/astronomical `judged_max_chars` defaults became
   the cap; preview_chars=0 fabricated an ellipsis snippet;
   metadata float 1e308 rode and `"a"`/`" a "` duplicated keys.
   All judged/bounded; error field names judged too.

## Verification
Guards `tests/test_knowledge_check_h_20261227.py` red 6 -> green 6.
Narrow regression guards + knowledge b-g + first guards: 55 passed
(`--noconftest`, high-load label; terminal state is CI). Ruff F,E9
clean. Premerge script not in sparse tree, not run honestly.
Tests zero deletions.

Unverified: CI terminal, full conftest, resident old tree, Windows
real machine, real account/embedding.
