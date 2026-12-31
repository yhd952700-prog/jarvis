# Playwright MCP audit (2026-12-29)

Object: microsoft/playwright-mcp, HEAD 75f4181, LICENSE原文 Apache-2.0
(verified in shallow temp clone, cleaned after; static audit only,
never run, no real desktop/account). Queue ~4.1万星 snapshot.

## What it is
MCP server for browser automation via Playwright accessibility
snapshots (structured tree, no vision needed). Caps opt-in
(vision/pdf/devtools), snapshot full/none + boxes, isolated or
persistent profile, storage-state, secrets file with redaction,
sensitive headers redacted by default, allowed/blocked origins
(blocklist before allowlist, wildcard port), allowed-hosts.

## Three piles
- Already stronger: approval gates (upstream SECURITY_MODEL says
  explicitly "not a security boundary", client must ask; run_code
  unsafe, no-auth HTTP transport, SSRF by design), Space isolation,
  CDP bind token judgement (Obscura batch), SSRF/egress judgement,
  secret redaction depth.
- Missing and learned (landed): origin allow/block judgement --
  Jarvis had no such authority. `browser_value.judged_origin_access
  / origin_may_request`: block before allow, wildcard port, exact
  scheme/port (default ports normalize), garbage URL/list entry
  refuses (None) instead of silently ignoring a mistyped block.
- Not learned: no-auth non-loopback transport, run_code_unsafe,
  allowed-origins as non-boundary, persistent shared profile
  default, Docker --no-sandbox.
- Registered triggers: accessibility-snapshot refs as element
  identity, snapshot-mode none to save context, caps opt-in
  (vision/pdf/devtools default off), sensitive-header redaction
  default in browser logs, isolated profile per Space.

## Mockery (global authors, point by point)
1. "Microsoft ships snapshot refs; you click by screenshot guess"
   -- registered trigger, not yet repaid.
2. "Our origin lists are documented non-boundary and still exist;
   you had no origin judgement at all" -- repaid this batch,
   stronger (garbage refuses).
3. "Caps default off; your tools all on by default" -- trigger.
4. "CI red, real backend unconnected, Windows unverified, no
   formal package" -- still owed, ci-watch owns.
Effect mockery: one judgement function is not a browser; until
snapshot refs and caps land in the real tool path this is a guard
rail beside a road not yet paved.
