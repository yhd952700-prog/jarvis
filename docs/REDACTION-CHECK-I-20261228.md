# REDACTION-CHECK-I 20261228

Scope: redaction residual new shapes; redaction a-g + pii a-h judged, not redo.
Probe temp-dir only, fake values, all three faces leaked/false-clean:
redact_text, leak_violations/contains_secret, leak_scan.scan_text.

## Defects fixed (sole authority src/common/redaction.py, REDACTION_VERSION 27->28;
## leak_scan.py independent rules mirrored, not shared regex)
1. Path-token URLs: magic-link/reset-password/invite/verify-email/<token>
   leaked whole; slug without digit/uppercase kept.
2. Vendor prefixes nvapi-/nfp_/as-/sk_car_ leaked.
3. SQL PASSWORD 'x' flagged but not masked; IDENTIFIED BY 'x' and
   Redis ACL SETUSER >password leaked all faces.
4. Quoted Bearer token remained after Authorization redaction, self-check clean.
5. Space/is codes: 验证码 123456, verification code is 123456, reset/magic
   code leaked; required/status words kept (digit or mixed-case value required).
6. invite_code=/magic_link= fields, X-CSRFToken header, bare session=<long>
   cookie segment leaked; session=active kept.
7. Evasion: sk%2D..., \u0073k-..., base64 label/prefix blobs
   (password:/api_key:/token:/secret:/sk-/Bearer) leaked.
8. Benign false positive: "reset password instructions..." masked
   instructions; stopword list added both faces.

## Verification
Guard tests/test_redaction_check_i_20261228.py red5 -> green6.
Narrow regression redaction all batches + property + pii g/h + leak f
50 passed/1 skipped (--noconftest, high load, CI terminal authoritative).
Version asserts in redaction-g/pii-g/pii-h updated 27->28.
Ruff F,E9 clean (see journal). Premerge script not in sparse tree, honest.
Tests zero deleted. Stock bad rows not rewritten/deleted.

## Deployment / unverified
Above shapes now masked/flagged; rescan old logs at v28.
CI terminal, full conftest, resident old tree, Windows real machine,
real accounts unverified. Bare mnemonic wordlist and bare 0x64hex
(private key vs tx hash indistinguishable) not judged.
