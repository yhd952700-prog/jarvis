# HTTP-CHECK 2026-12-27

Scope: http residual exact/secret/unbounded shapes; httpx-check,
header-check, bearer/host/origin/cors judged surfaces not redone.
Probe in temp dir first, all hit. Judgement stays sole authority
`src/common/http_value.py`; body snapshot in `http_client`.

Defects fixed:
1. evil str subclass method upper() forged DELETE; giant method.
   Exact str, <=32.
2. Timeout duck-type property hooks crashed/echoed; evil numeric.
   Exact int/float; only exact httpx.Timeout, vars read.
3. URL evil subclass, bidi/surrogate, 2MB unbounded, secret-shaped
   hostname accepted. Exact bounded 16384, Cf/Cs/Cc rejected,
   secret hostname rejected (redaction authority). Legit secret
   query/path (Telegram/Trello) is caller intent, not rejected.
4. Params evil Mapping items() judged then original handed to httpx
   re-read forging secret params; secret-shaped keys, giant int
   crash, 200k unbounded, evil/bidi values. Exact dict/pairs,
   bounded, returns judged pairs snapshot; caller never re-read.
5. Auth evil str, CRLF username, empty user; transport/auth
   property hooks crashed/echoed. Exact bounded text, class-level
   callable lookup only.
6. Body: evil dict json/data re-read, giant int crash, evil text,
   bare-string files, bytes subclass content. Judged exact/bounded
   snapshot copy for json; form data judged dict; files exact
   pairs bounded; content exact bounded.

Verify: guard tests/test_http_check_20261227.py red 4 -> green 4;
narrow regression guard+httpx+global28+global29 23 passed
(--noconftest, high load, CI terminal authoritative); ruff F,E9
clean; premerge script absent in sparse tree, tests zero deletion.
Stock bad rows not rewritten/deleted. Unverified: CI terminal,
full conftest, resident old tree, Windows, real upstream.
