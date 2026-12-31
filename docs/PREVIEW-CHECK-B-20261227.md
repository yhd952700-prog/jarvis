# Preview check b (2026-12-27)

Scope: preview residual shadow/invisible/consistency shapes.
preview-check (2026-12-26) judged containers/repr, empty-handle
widening, host control chars, userinfo/query echo; not redone.
Judgement stays in sole authority `src/common/preview_value.py`
(shadow fold delegated to `principal_names.shadow_fold_text`,
secret shape to `session_value.secret_shaped_text`, Windows
alias components to `path_value.alias_component_or_none`).

Defects fixed (probe-first, temp dir only):
1. Label secret/shadow/invisible: exact, space-split and
   separator-split secret labels echoed as provider/model/
   endpoint name; noncharacters, fillers, Zl/Zp, bidi controls
   rode; pure punctuation was a label; fullwidth/NBSP spellings
   were second identities. Now secret/invisible/pure-
   punctuation read "", NFKC + Zs collapse is one identity,
   accented/star/Cyrillic names kept.
2. api_key input split out: `label_or_empty` was borrowed for
   the discovery-preview key input; new `secret_input_or_empty`
   keeps the key verbatim (bounded, no invisible riding) so
   label secret rejection does not break discovery.
3. Entry alias/secret: CON.html, ADS colon, trailing dot,
   secret-shaped and noncharacter entries passed. Now refused;
   drive-letter workspace roots and normal pages kept.
4. Handle shadow: fullwidth handle was a second identity,
   mixed homoglyph/pure-punctuation/secret handles passed.
   Now NFKC canonical, homoglyph/punctuation/secret refused.
5. URL path secret echo: secret in the base_url path segment
   (exact, separator-split, percent-encoded) and noncharacters
   echoed. Now the echo refuses; clean /v1 echoes verbatim.
6. Idle/count exactness: giant int idle crashed float(),
   -0.0 non-canonical, evil int subclass hooks ran in
   message_chars. Now bounded exact judgement, -0.0 -> 0.0.

Guard tests/test_preview_check_b_20261227.py red 6 -> green 6.
Narrow regression preview b + preview 20261226 + model
discovery preview + discovery-f: 22 passed (--noconftest,
high load, CI terminal authoritative). Ruff F,E9 clean.
Stock bad rows read-cleaned only, not rewritten/deleted.
Unverified: CI terminal, full conftest, resident old tree,
Windows real machine, real accounts.
