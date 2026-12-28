# Discovery-check e (2026-12-27)

Scope: discovery residual exact/secret/unbounded + embedded-IPv4
host forms. Prior a/b/c/d and caldav-b judged surfaces not
redone; probes in temp dir only, all confirmed before fixing.
Judgement stays in the sole authority
`src/common/discovery_value.py`.

True defects fixed:
1. Embedded-IPv4 IPv6 forms classified by the outer address:
   NAT64 `64:ff9b::a9fe:a9fe` (metadata) and `64:ff9b::c0a8:101`
   read "public" and passed the private-literal gate carrying a
   credential; `::127.0.0.1` and mapped `::ffff:127.0.0.1` never
   read as the owner's loopback. Embedded forms (NAT64 well-known
   and local-use, mapped, compatible, 6to4) now classify by the
   embedded address. The caldav-b fixture asserting mapped
   loopback as private was synced to this classification (the
   loopback authority already read mapped as loopback).
2. Invisible shadow spellings rode the catalog: Zl/Zp/CGJ in
   display/protocol/method, pure-combining-mark display names,
   NFD model ids duplicating their NFC form as a second row,
   NBSP model/display variants. Zl/Zp/CGJ reject, NFC/Zs fold,
   pure-mark names read absent; emoji variation selectors stay
   legal in display text.
3. Bare hex-letter host labels (cafe, deadbeef, abc123) read as
   numeric garbage/private and were refused, though resolvers
   never read them as inet_aton numbers. Only digit and
   0x-prefixed parts are numeric attempts; numeric garbage
   (999.1.1.1, 1.2.3.4.5, 4294967296, 0xzz) still fails closed.
4. An upstream echoing the API key with an invisible character
   inserted (zero-width, CGJ, Zl/Zp, variation selector) was
   reassembled into the plain key by the error-message
   whitespace join, past exact-match redaction. Upstream text
   judgement drops invisible insertions first.
5. Gemini method case variants (`GenerateContent`) judged as
   no-text capability; methods now judge case-insensitively,
   same as ollama families.

Guard: tests/test_discovery_check_e_20261227.py red 5 -> green 5.
Narrow regression discovery e+d+guards+caldav-b 29 passed
(--noconftest, high load; terminal state is CI's).
Stock bad rows not rewritten/deleted (Hughes approved deletion:
backup + list + CI-green round). Unverified: CI terminal, full
conftest, resident old tree, Windows real machine, real upstream.
