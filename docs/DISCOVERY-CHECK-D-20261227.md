# Discovery-check d (2026-12-27)

Scope: discovery residual exact/secret/unbounded + host-literal
spellings. Prior a/b/c judged surfaces not redone; probes in temp
dir only, all confirmed before fixing. Judgement stays in the sole
authority `src/common/discovery_value.py` (secret shape delegates
`session_value.secret_shaped_text`, model shape `provider_value`).

True defects fixed:
1. Alternate IP/localhost spellings slipped the private-literal
   SSRF gate carrying a credential: decimal/octal/hex inet_aton
   forms (3232235521, 2852039166 metadata, 192.168.1, 10.1) and
   trailing-dot names read public. `host_class_or_none` now
   classifies loopback/private/public for every spelling
   (2130706433/127.1/localhost./sub.localhost = owner's explicit
   loopback; numeric garbage fails closed private).
2. Giant int timeout/latency/price crashed float() OverflowError
   out of discover_models (never-raise contract). Exact bounded
   `_finite_float` in provider_value reads garbage as None.
3. Secret-shaped display name / model id / method / protocol rode
   the catalog/UI; raw-length-unbounded strip/NFC scans. Raw
   length first, secret-shaped rejected, string-set entries
   stripped/bounded; ollama ` CLIP ` and gemini padded method
   now judge capabilities truthfully.
4. Percent-encoded API key echoed by upstream rode the error
   message; encoded/case variants redacted.
5. Garbage ports (:99999/:0/:abc) judged valid base URLs and rode
   to the transport; base_url judgement rejects them, and
   database_url_for_display no longer crashes on a garbage port.

Guard: tests/test_discovery_check_d_20261227.py red 5 -> green 5.
Stock bad rows not rewritten/deleted (Hughes approved deletion:
backup + list + CI-green round). Unverified: CI terminal, full
conftest, resident old tree, Windows real machine, real upstream.
