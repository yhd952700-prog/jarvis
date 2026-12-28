# network-check-f 20261228

Scope: network residual new shapes; network first/b remote/c
exact-secret-unbounded/d shadow-invisible-consistency, egress
a-e, lan/proxy/httpx judged, not redo. Probe temp-only first.
Judgement stays in sole authority `src/common/network_value.py`;
endpoint host/path delegates provider base-url authority.
24 opponents mockery stays on until they mock us as 变态真狠.
Repaid points: traversal identity is a second destination,
separator-split secret rides payload/errors, garbage endpoint
becomes a transport target, downgrade marker can be spoofed.

## Defects fixed
1. Traversal/empty-segment/backslash/double-colon identities
   (`../alice`, `a/../b`, `./alice`, `alice//bob`, `alice\bob`,
   `alice::bob`) accepted beside the bare destination. Now
   refused; `llama3:8b`/`read:docs`/`svc.*`/`*`/café/中文 keep.
2. Separator-split secret (`s.k-…`, `s@k-…`, `ghp/.…`) rode
   errors/payload/keys; PUA/unassigned shadow glyphs rode
   errors/payload/history path; encoded traversal history
   segment (`%2e%2e`) accepted. Now word-boundary separator
   compaction/folding judged, Co/Cn refused, encoded
   navigation segment refused; benign `docs/guide: intro`,
   emoji VS, café path keep. Payload -0.0 normalises to 0.0.
3. Expiry before creation read as a real deadline in the
   projection and `from_dict`. Now projection reads None,
   `from_dict` refuses.
4. Adapter endpoint unjudged: `javascript:`, space host,
   wrong-scheme, query and secret-path endpoints became a
   transport target, and a post-construction tampered HTTP
   endpoint reached the client. Now `judged_endpoint` (scheme
   must match protocol, provider base-url host/path judgement)
   at construction and re-judged at HTTP send; localhost/ws/
   inproc/a2a/mcp defaults keep.
5. Caller-preset `x-protocol-downgraded`/`protocol_downgraded`
   (and case-variant route headers) survived routing as a
   spoofed audit record when no downgrade happened. Now
   stripped before the real markers are written.

## Verification
Guard `tests/test_network_check_f_20261228.py` red 5 -> green 5.
Narrow regression network a/b/c/d/f 29 passed (`--noconftest`,
high load, terminal state by CI). Ruff F,E9 clean. Premerge
script not in sparse tree, not run, stated honestly. Tests
zero deleted.

Residual: stock bad rows not rewritten/deleted (Hughes approved
deletion; needs backup+list+CI-green round, no data deleted
here). Deployment: traversal identities, garbage endpoints
and spoofed downgrade markers now refused/stripped. Unverified:
CI terminal state, full conftest, resident old tree, Windows
real machine, real external transport accounts.
