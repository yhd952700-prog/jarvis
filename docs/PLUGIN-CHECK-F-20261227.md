# PLUGIN-CHECK-F 20261227

Plugin residual exact/secret/unbounded/invisible/consistency shapes;
plugin a-e judged surfaces not redone. Probe (temp dir only) first,
all proved. Judgement stays sole authority
`src/common/plugin_value.py` (vault entry/field delegate
`vault_value`, secret shape delegates redaction).

## True defects fixed

1. Invisible shadow identities: Zl/Zp separators, CGJ and
   variation selectors split one visual label/id/tool name into
   shadow spellings; legitimate ZWNJ/ZWJ names were refused.
   Now refused / kept respectively.
2. Plugin id / module path: percent-encoded traversal, Windows
   reserved names (CON, con.txt) and trailing dots rode as ids;
   digit/hyphen-start and keyword module parts reached import.
   Namespaced colon ids (`memory:p:1.0.0`) and internal-hyphen
   module parts keep working.
3. Garbage caps crashed judgement, astronomical caps widened it;
   caps are exact bounded ints. Stored text: ESC/Zl control text
   rode, giant strings were whole-normalised before truncation;
   now slice-first and control text refuses (newline/tab kept).
4. Read scans materialised giant sets/lists; capabilities/tools/
   vault/permissions now islice-bounded.
5. Vault ref: traversal entry_id, garbage field, `PATH=/tmp` /
   spaced inject_as and duplicate inject_as rode; entry/field
   delegate vault_value, inject_as is a plain identifier.
6. Translate result: giant-int confidence crashed isfinite;
   empty/bidi text and garbage languages rode as success.
   Confidence exact bounded, text non-empty invisible-free,
   language tag shape only.

## Verification

Guards `tests/test_plugin_check_f_guards.py` red 5 -> green 6.
Narrow regression plugin a/b/c/d/e/f 28 passed (`--noconftest`
high-load labelled, AUDIT_DB_PATH temp; terminal state is CI).
Ruff F,E9 clean. Tests zero deletion.

Stock bad rows read-cleaned only, not rewritten/deleted (Hughes
approved deletion needs backup + list + CI-green round; no data
deleted here). Unverified: CI terminal, full conftest, resident
old tree, Windows real machine, real accounts.
