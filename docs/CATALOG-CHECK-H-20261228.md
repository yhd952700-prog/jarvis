# CATALOG-CHECK-H 2026-12-28

Scope: catalog residual registry/url/read/pricing shapes;
first/b/c/d/e/f/g and label a-f judged surfaces not redone.
Judgement stays with sole authority `src/common/catalog_value.py`
(shape judgement shared by both label faces, pricing key table
delegates `price_value.PRICING_KEYS`). 24-house mockery stays on
until they mock us as 变态真狠; this batch repays: registry face
weaker than label face, encoded-separator traversal base_url,
garbage prefix hiding stored rows, shadow pricing keys.

## True defects fixed (probe first, temp dir only)
1. Registry label shape parity: `registry_label_or_none` called
   `label_or_none(allow_reserved=True)` for dotted registry ids
   and skipped the label-check-f shapes, so `alice/../bob`,
   `alice//bob`, `/alice`, `c:/alice`, `&#118;ision`, `conin$`,
   `alice:ads.txt`, `(null)`, `[agent:alice]`, `..;alice` rode
   as capabilities beside the bare spelling. Traversal/entity/
   $-device/wrapped judgement is now one shared helper both
   faces call; `jarvis.memory.search`, `system.status`, `a/b`
   keep.
2. base_url encoded traversal / split secret: `/%2e%2e%2fadmin`,
   `/..%2fadmin`, `/..;/admin`, `/%252e%252e/admin`, `/%2fadmin`,
   `/a/....//b`, `//v1`, empty fragment `/v1#`, empty userinfo
   `https://@host`, zone id `[fe80::1%25eth0]`, and comma/
   semicolon split secrets (`?x=s,k-<token>`, `/s;k-<token>`)
   rode into routing. Now refused; `/100%25`, `/a;b` keep.
3. base_url canonical identity: `HTTPS://EXAMPLE.COM:443/v1`,
   `http://Example.COM.:80/v1`, `münchen.example` vs
   `xn--mnchen-3ya.example`, `[0:0::1]` were second routing
   profiles beside the canonical spelling. Scheme/host/port
   now canonicalize (IDNA, trailing dot, default port dropped,
   IPv6 compressed); path/query/params verbatim.
4. Read-surface garbage prefix: 64 namespace capability keys
   read `{}` with `vision=True` behind them; 128 bad task
   rules read `[]` with a chat rule behind them (prefix
   islice caps). Both now scan bounded 10000 and collect
   the judged cap.
5. Pricing known-key shadow/text: `{"input_per_1m": "free"}`,
   `Input_Per_1M`, `input-per-1m`, `input per 1m` passed the
   write face yet never price (price authority reads exact
   keys/numbers only). Now refused; `Currency` canonicalizes
   to `currency`; unknown text fields (unit) keep. Preset
   shadow known keys (`ID`, `Base_URL` beside exact keys)
   now refuse the row instead of silently dropping.

## Verification
Guard `tests/test_catalog_check_h_20261228.py` red 5 -> green 5.
Narrow regression catalog all batches + label a/d/e/f
53 passed; preset b/c/d + price-sweep 20 passed
(`--noconftest`, high load; CI is terminal).
`test_preset_check_guards.py` collection error
(subscription preset shape) reproduces at baseline
66c744f76 in the label-f tree, pre-existing, not this batch.
Ruff F,E9 clean. Premerge script not in sparse tree, not run,
stated. Tests zero deletion.

Residual: stored bad rows read-cleaned/skipped, not rewritten/
deleted (Hughes approved deletion; backup + list + CI-green
round). Deployment: traversal/entity registry ids, encoded-
separator/fragment/userinfo/zone base_url, shadow pricing
keys and shadow preset keys now refused; base_url stored
canonical. Unverified: CI terminal, full conftest, resident
old tree, Windows real machine, real accounts.
