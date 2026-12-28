# KNOWLEDGE-CHECK-G 2026-12-27

Scope: `src/common/knowledge_value.py` authority itself residual
exact/secret/unbounded shapes. knowledge-check a-f, sweep2,
bound-scope and the TS cores were not redone. Probe first,
temp-only; stock bad rows are read-face cleaned, never rewritten
or deleted in this batch (Hughes-approved deletion still needs
backup + list + CI-green round).

## True defects (probe-proven) and fixes

1. Evil hooks fabricated shapes: str-subclass `strip()` turned a
   bogus label/scope/text into `admin`, list/dict subclasses
   fabricated owners/tags/roster/metadata/source/store rows,
   evil int/float/enum-str were accepted as page/count/
   confidence/score/visibility. Exact types only now; raw
   length judged before any scan.
2. Secret-shaped and bidi/unsafe text rode identity, label,
   scope, text, tags, roster, metadata values and hit/source
   snippets; `passwd`/`access-token` metadata keys were not
   sensitive. Secret shape delegates to
   `session_value.secret_shaped_text`; Cc/Cf/Cs/Zl/Zp rejected
   (multiline body text keeps \n\t\r); sensitive keys judged
   after alphanumeric normalization (`apiKey`, `access-token`).
   Document body (`judged_content`) keeps secret-shaped owner
   content but rejects surrogates/controls that crash encoders.
3. Unbounded shapes: 200k owners, 200k metadata keys, 500k-entry
   tag scan, shared-DAG metadata expansion, megabyte whitespace
   scope text. Owners/tags/roster/metadata now capped with
   node + character budgets.
4. Garbage caps crashed comparisons (`cap="evil"`); giant ints
   crashed confidence/score float conversion and rode metadata.
   Caps judged exact/bounded, giant ints clamp or read None,
   non-finite floats and giant ints read None in metadata.
5. Visibility vocabulary: an evil mapping's `__contains__`
   could widen visibility; exact containers only (a rank
   dict's keys are the vocabulary).

## Verification

- Guards `tests/test_knowledge_check_g_20261227.py`: red 5 ->
  green 5.
- Narrow regression guards + b/c/d/e/f + context + sweep2 +
  bound-scope: 63 passed (`--noconftest`, high-load label;
  terminal state is CI). space-converge/memory reds verified
  identical on the clean stash baseline (sparse-tree env).
- ruff F,E9 clean. Tests zero deletions.

Unverified: CI terminal, full conftest, resident old tree,
Windows real machine, real account/embedding.
