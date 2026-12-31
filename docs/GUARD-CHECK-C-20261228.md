# Guard check c 2026-12-28

Scope: guard residual new shapes; guard-check
20261226/27/b, payload-check-b, redirect a-d judged
surfaces not redone. Probe only temp dirs, guard
tests/test_guard_check_c_20261228.py red 5 (+ DAG probe
~26s) -> green 6. 24 opponents mockery stays on per
Hughes until they mock us as perversely ruthless; repaid
here: internal shadow-whitespace path, blank duplicate
keys, DAG expansion blow-up, long/shadow echo keys,
namespace space ids, secret-shaped names.

True defects fixed (sole authorities guard_value for path
shape, input_guard orchestration delegating secret to
payload/distill, shadow keys to catalog, Space identity
to space_value + principal shape, no local copies):
1. Shadow whitespace inside a path (a<NBSP>b.txt and
   U+2000-200A/202F/205F/3000/1680) posed beside the
   regular-space name. Only the plain space keeps;
   café/my file.txt keep.
2. scan_json_shape: blank/shadow-blank duplicate keys
   ({"":1," ":2}) squashed to empty and slipped the
   duplicate check, last-wins. One blank identity now
   refuses. Scan text over 4 MiB refuses instead of
   char-scanning unbounded (gateway callers scan <=2 MiB).
3. ensure_json_serializable: shared-subobject DAG judged
   once via seen set, then json.dumps expanded it
   exponentially (depth-25 doubling ~26s). Expanded
   visits count toward the node cap, cycles refuse via
   active path, small sharing passes; depth check judges
   expanded visits too. Payload-b DAG expectation updated
   to the refusal (strengthened, not lowered).
4. trim_for_error: list(value.items()) materialised a
   huge dict before slicing, a 5000-char key rode the
   echo whole, shadow-duplicate keys both rode. Bounded
   iteration, key length cap 64, one shadow identity.
5. normalize_optional_space_id: slash/colon namespace
   ids (a/b, a:b), Windows device ids (con) passed, and
   fullwidth spellings returned uncanonicalised beside
   the bare id. Judgement/canonical form delegate to
   space_value plus principal shape/edge on the canonical
   id; padded input strips to canonical (caller contract
   restored), café keeps.
6. Secret-shaped names (split spelling too) rode into
   org/project name display. normalize_required_name
   refuses via payload secret_text; "password manager"
   and café prose keep.

Validation: guard c 6 + b 4 passed; narrow regression
guard 20261227/b-guard/payload-b/path-pilot/five24
space-authority 30 passed, redirect d/c + space-c 10
passed (--noconftest, high load, terminal CI
authoritative); five24 full file 4 reds are sparse-tree
sidecar absence / unrelated validation count, not this
batch; ruff F,E9 clean; premerge script not in sparse
tree, not run honestly; tests zero deletion.

Deployment: internal shadow-whitespace paths, blank
duplicate JSON keys, oversized scan text, expanded-DAG
metadata, namespace/device space ids and secret-shaped
names now refuse; space ids return canonical form.
Residual: stock bad rows not rewritten/deleted (Hughes
approved deletion needs backup+list+CI-green round).
Unverified: CI terminal, full conftest, resident old
tree, Windows, real accounts.
