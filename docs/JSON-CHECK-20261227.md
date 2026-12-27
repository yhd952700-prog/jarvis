# JSON-CHECK 20261227

Scope: `src/common/json_codec.py` residual surfaces (loads_or,
json_safe_inputs, deep_merge, merge_known_fields). Parse-check
llm-json/parse_json_object, atomic JSON file judgement and
upgrade-marker strict reads not redone. Probes temp-only first
proved all. Judgement stays in the sole codec authority, secret
key names delegate `redaction._is_secret_key`; documented codec
semantics stay (legacy NaN/Infinity literals load, dumps writes
null, extended types degrade, override wins, known fields only).

## True defects fixed
1. `loads_or` promised never-raise, but an evil str subclass
   `__eq__` crashed it echoing secret. Exact-copy judgement
   first, garbage types read fallback, parser exceptions of any
   kind read fallback.
2. `json_safe_inputs` rode secret-named keys plaintext at any
   depth into task snapshots (disk + frontend). Masked
   `[REDACTED]` (`monkey`/`api_key_id` not misjudged).
3. `json_safe_inputs` fallback crashed on evil `__str__` hooks
   echoing secret, kept NaN as invalid JSON, and accepted
   unbounded text/depth. Unknown values degrade to a neutral
   type marker without running hooks; cycles/depth/nodes/text
   bounded; non-finite floats degrade to text; extended types
   (datetime/Path/Decimal/UUID/Enum/set/bytes) keep degrading.
4. `deep_merge` crashed on garbage base/override and evil nested
   dict hooks, aliased both sides' containers (caller mutation
   poisoned base/override), and RecursionError'd on deep/cyclic
   YAML-anchor shapes. Garbage judges to empty, exact/unbound
   access, both sides deep-copy, depth/node bounded.
5. `merge_known_fields` mutated the caller's empty template,
   aliased raw nested values, crashed on evil dict hooks and
   returned garbage non-dict templates. Fresh record, nested
   deep-copy, garbage template judges to `{}`; legitimate
   principal-record secret fields are preserved (this surface is
   the credential record itself, not a snapshot).

## Verification
Guard red (5 failures observed, deep/cyclic case timed the run
out) -> green 7 passed. Narrow regression guard + orjson codec +
rust codec equivalence 52 passed / 2 deselected (timing), and
backend-five12/15/23/24 json/merge selection 13 passed / 1 red
pre-existing at HEAD (five15 source-string assertion vs
atomic_write formatting, untouched by this line), `--noconftest`
high-load labelled, CI terminal authoritative. Ruff F,E9 clean;
premerge recorded in journal.

Residual: stock bad rows read-cleaned/skipped, not rewritten or
deleted (Hughes approved deletion; backup+list+CI-green round,
this line deleted no data). Unverified: CI terminal, full
conftest, resident old tree, Windows real machine, real
model/account.
