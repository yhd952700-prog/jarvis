# Vapid check 2026-12-27

Scope: VAPID signing / payload encryption / default poster /
push-directory residual faces. Push first batch + b and
notify/notification judged faces not redone. Probes ran in
temp directories only, fake secret, before any fix.
Judgement stays in the single authority
`src/common/notify_value.py`; py-vapid / pywebpush remain the
crypto authorities, judgement only gates their inputs.

## True defects fixed

1. **Audience signed verbatim**: `_vapid_authorization` signed
   http, IP-literal, bad-port (99999), secret-fragment,
   secret-host and newline audiences into the JWT `aud`
   claim; list/None/int crashed with library TypeErrors.
   Now `vapid_audience_or_none`: exact str, bare https
   origin only (no userinfo/path/query/fragment, no IP or
   localhost/underscore host, port absent/443, never
   secret-shaped/control-bearing), else ValueError before
   signing.
2. **Encrypt/decrypt shapes unbounded**: str/None plaintext
   crashed inside pywebpush, 200KB plaintext encrypted into
   a body no push service accepts, evil bytes/str subclasses
   rode through, a 4-byte auth secret was accepted, secret
   endpoint text rode into the subscription object, decrypt
   took evil/huge bodies and garbage private keys crashed
   with AttributeError. Now exact bounded plaintext
   (64KiB, multi-record contract kept) / ciphertext
   (16KiB), decoded-shape keys (65-byte point, 16-byte
   auth), judged https endpoint, exact EC P-256 private
   key; garbage is a neutral ValueError.
3. **Evil host/IP hooks**: `_host_allowed` trusted an evil
   str subclass `endswith()` (any host allowed);
   `_ip_is_public` took subclass shapes. Exact str +
   bounded now.
4. **`_b64url_decode` unbounded**: evil str and 2M-char
   inputs decoded whole. Exact str, 1024 cap.
5. **Symlinked push directory**: a planted `push ->
   elsewhere` link put the VAPID private key (and store)
   outside the data directory. `_judged_push_dir` refuses
   a symlinked push dir on key load/create and store
   load/save (load fail-closed empty).
6. **Default poster verbatim**: CRLF header values, secret
   URL, http URL and 1MB bodies forwarded as-is. Now
   judged https URL (no userinfo/fragment/secret), exact
   bounded ciphertext body, exact header dict with token
   keys and no CRLF/control values.

## Verification

- Guard `tests/test_vapid_check_20261227.py`: red 5 first,
  then **5 passed**.
- Narrow regression guard + push 20261226/20261227/b +
  notify 20261226/20261227 + pywebpush equivalence +
  tasks/test_webpush: **63 passed / 1 red** (ledger test,
  sparse tree missing `sidecar/src/server.ts`, environment;
  `--noconftest` high-load label, CI is terminal).
  approval_push failures under `--noconftest` verified
  baseline-same via stash in the first worktree.
- ruff F,E9 clean; tests zero deletions.

## Residual / unverified

Stock bad rows are read-cleaned/skipped, never rewritten or
deleted here (Hughes approved deletion; needs backup + list
+ CI-green round). Unverified: CI terminal state, full
conftest suite, resident old tree, Windows real machine,
real browser subscription / real push service. TTL is
hardcoded 86400 with no urgency/topic headers (existing
contract, not a defect found). Worktree note: the first
worktree (`YHD-vapid-check-20261227`) picked up another
line's uncommitted replay changes and this line's edits
were lost there; work was redone in
`YHD-vapid-check-b-20261227`, replay files untouched.
