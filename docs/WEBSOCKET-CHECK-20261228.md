# WebSocket check 2026-12-28

24 opponents mockery stays on (Hughes order) until they mock
us as perversely ruthless. This batch repays: cross-site page
could handshake straight to the loopback port.

## Defects (probe-proven, temp dirs only)
1. HostGuard checked Host only for websocket scope, then
   passed to inner app. Origin check lived in a2a._ws_viewer,
   but /v1/a2a/ws/status was deleted and _ws_viewer has no
   caller: any WS route mounted in the gateway relying on
   the guard was CSWSH-open (cross-site/null Origin), while
   HTTP writes had an Origin gate.
2. Duplicate handshake headers (sec-websocket-key/version/
   protocol/extensions, upgrade, cookie) were not in the
   conflict list: downstream first-wins vs proxy/framework
   reads could disagree (handshake ambiguity). Probe:
   conflicts=() for all six before fix.

## Fix
- New sole authority src/common/websocket_value.py:
  WS_CONFLICT_HEADERS + websocket_handshake_allowed
  (same-origin via origin_value; allowlist/loopback/LAN
  exact bool from guard; no-Origin token clients kept;
  Sec-Fetch-Site cross-site without Origin fail-closed;
  evil str/bytes/oversize fail-closed).
- HostGuardMiddleware: conflict list += WS headers;
  websocket branch Origin gate before inner app,
  close 1008 + SECURITY_REJECTED cross_site_websocket
  (origin value not logged).

## Deployment note
Duplicate differing Cookie/Upgrade/Sec-WebSocket-* headers
now reject (400 HTTP / 1008 WS); same-value repeats pass.
Cross-site Origin WS handshakes now reject at guard;
same-origin and allowlisted origins pass; no-Origin local
clients unchanged (endpoint token still required).

## Verification
Guard tests/test_websocket_check_20261228.py 4 passed
(--noconftest, sparse tree, high load labelled; CI terminal
decides). Narrow regression = guard (origin/http_headers
suites not in sparse tree). ruff F,E9 clean. Tests zero
deleted. Stock bad rows untouched.
Unverified: CI terminal, full conftest, resident old tree,
Windows real machine, real browser WS client.
