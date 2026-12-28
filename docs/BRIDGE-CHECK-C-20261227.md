# BRIDGE-CHECK-C 2026-12-27

Scope: MCP client bridge residual (classify / manifest / build /
store / rpc result+discovered). mcp-check a-d and rpc-check
judged surfaces not redone; probes temp-dir only, all hit.
Judgement stays in sole authorities `src/common/mcp_value.py`
(secret key/text) and `src/common/rpc_value.py` (remote-call
shapes); bridge/store consume them.

## True defects fixed
1. Read verbs were substrings: forget (contains get),
   blacklist (list), already (read), timeout (time) classified
   read and were exposed without approval. Read verbs are
   tokens now; destructive/action tokens expanded (forget,
   blacklist, change, toggle, append, reset, cancel, flush,
   clear, expire, void, upsert, mutate, alter, switch, pay,
   charge, lock/unlock, close, start/stop, pause/resume,
   retry, run). Chinese markers keep substring form.
2. Plural/spaced locator params (paths, urls, directories,
   filenames, "p a t h") bypassed arbitrary-resource
   classification. Singularised + compact spelling judged;
   arbitrary-access markers add directory/folder/host/
   endpoint/command/whole-disk spellings.
3. Slug identity collision: a/b vs a_b vs "a b" and non-ASCII
   tool names shared one tool_id, so dedup/authorization saw
   whichever tool came first (write vs read). Lossy slugs gain
   a short hash of the exact spelling; lossless ids unchanged.
   Registry name/capability derive from the same identity.
4. Shadow secret keys (api<ZWSP>key, "api key", fullwidth,
   pass-word) kept plaintext env/headers out of the vault,
   rode args and URL query/fragment, and shadow env/headers
   fields echoed unredacted. `mcp_secret_key` canonical
   judgement in mcp_value; redact covers shadow fields;
   vault: prefix strip+case-insensitive so a shadow spelling
   never literal-sends or migrates as plaintext.
5. Binding identities: invisible/secret-shaped space_id /
   visible_bots stored and echoed; now judged by
   `mcp_identity_or_none`. Server list capped 512.
6. RPC result/discovered: external secret (incl. split
   "sk- <token>" after a word -- whole-text compaction glued
   the preceding word and missed it; adjacent-token windows
   now scanned in mcp_value._secret) rode verbatim to the
   model; evil str/dict/list subclasses ran hooks in
   judgement. Exact types, secret refusal in result text /
   structured content / annotations / schema, discovered
   description judged (4000 cap, secret/invisible empty),
   -0.0 canonical.
7. Discovered cache: shadow server keys, unbounded tools /
   descriptions / manifests rode into chat+authorization
   surface. Capped 512 servers/tools, description judged,
   manifest size-capped, canonical server name first-wins.
8. Snapshot alias: build_tools captured caller cfg by
   reference; mutating enabled/command/env after build
   rewrote the executing authorization snapshot. Frozen copy.
   Adapter cache capped 512 with oldest-session eviction
   (lock table already capped); authorized ids slice 512.

## Verification
Guards `tests/test_bridge_check_c_guards.py` red 7 -> green 7.
Narrow regression mcp b/c/d + sweep2/sweep3 + rpc guards
49 passed (--noconftest, high-load label; mcp-check first
batch collection needs fastmcp, absent in tools venv --
existing environment, terminal state per CI). Ruff F,E9
clean. Tests zero deleted.

Residual: stock bad rows read-surface cleaned, not rewritten
or deleted (Hughes approved deletion; needs backup + list +
CI-green round). Unverified: CI terminal, full conftest,
resident old tree, real MCP server/account, Windows.
