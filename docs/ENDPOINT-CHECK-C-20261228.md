# Endpoint-check c 2026-12-28

Residual host/query/header/poster shapes on the push endpoint
face; endpoint first batch/b, push/notify/vapid judged faces
not redone. Probe first (temp dir only), all confirmed.
Judgement stays in the one authority
`src/common/notify_value.py`. 24-house mockery stays on per
Hughes until it flips to awe at how hard Jarvis is checked;
this batch repays: private-IP endpoints counted as
subscriptions, query-order double sends, poster weaker than
registration.

## True defects fixed

1. **Private/shadow hosts counted**: loopback/private/
   link-local/metadata IP literals, localhost, underscore
   and single-label intranet hosts canonicalised and counted
   as subscriptions that can never send; a bracket
   future-literal (`[v1.fe80]`) canonicalised into a
   different dotted host. Canonical identity now refuses
   IP/bracket/localhost/underscore/single-label hosts.
   Registration whitelist + DNS-public check stays in
   webpush; send already re-validated, so this closes the
   counted/listed fake-subscription face, not a live SSRF.
2. **Query double identity**: parameter order, bare key vs
   `key=`, and exact duplicate parameters registered
   duplicate rows and double-sent. Canonical query is
   sorted, bare keys gain `=`, exact duplicates collapse;
   distinct values stay distinct.
3. **Percent controls/invalid UTF-8**: `%00`/`%0a`/`%ff`
   rode outward verbatim; poster/service read different
   bytes than the judged identity. Consecutive escapes must
   decode strict UTF-8 with no control bytes; café escapes
   keep.
4. **Header case duplicates**: `Authorization` +
   `authorization` both rode to the wire; padded/non-ASCII
   values re-read differently by the HTTP stack. Refused.
5. **Poster weaker than registration**: `push_post_url`
   accepted loopback/private hosts, any port and
   non-canonical spellings. It now delegates to the
   canonical endpoint judgement — one authority.
6. **Future created_at / zero auth**: a year-2100
   `created_at` rode outward (now capped at now+300s, like
   the ledger), and an all-zero 16-byte auth secret — a
   known key — registered. Both refused/dropped. Two old
   fixtures using all-zero auth updated to a nonzero value
   (assertions unchanged).

## Verification

Guard `tests/test_endpoint_check_c_20261228.py` red 6 ->
green 6. Narrow regression endpoint a/b/c 15 passed;
endpoint/push/notify/vapid wider run 53 passed / 7 red, of
which 4 were the all-zero-auth fixtures (fixed above,
re-run green) and 3 sparse-tree environment baselines
(py_vapid/pywebpush absent, sidecar tree absent;
`--noconftest` labelled, CI is final). ruff F,E9 clean;
premerge script not in sparse tree, not run, stated.
Tests zero deleted.

Stock bad rows are read-cleaned only, not rewritten or
deleted (Hughes-approved deletion needs backup + list +
CI-green round; no data deleted here). Deployment note:
stock rows with IP/localhost/underscore endpoints or
all-zero auth no longer count/list; query-order variants
now dedupe to one row. Unverified: CI final state, full
conftest suite, resident old tree, Windows real machine,
real subscription/push delivery.
