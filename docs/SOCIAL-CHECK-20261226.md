# Social check 2026-12-26

Scope: social registry (`src/integrations/social_adapters.py`,
Hughes order Meta trio -> TikTok -> YouTube ->
LinkedIn/Pinterest/Reddit -> Bluesky/Mastodon -> X paid ->
Xiaohongshu last browser route), Meta publish adapter
(`src/integrations/meta_social_adapter.py`), social draft
queue (`src/ai/social_queue.py`). Chat-connect surface was
covered by its own batch; platform whitelist / scheduling
judgement stays with the registry / TS core.

Sole shape authority: `src/common/social_value.py`.

Defects probed first, then fixed:

1. Blank env token read connected (Facebook+Instagram both);
   publish passed the token gate on whitespace. Only a real
   token value counts now.
2. Registry mutable: mutating handed-out rows or the module
   `PLATFORMS` table flipped Xiaohongshu `official` and its
   token env. Authority registry is private; `PLATFORMS` is
   a snapshot, rows are cleaned copies, flags only true True.
3. Paid X had no distinct spend gate; generic publish
   approval now stops at `paid_spend_approval_required`
   (Hughes approves spend before any top-up).
4. Meta write shape rode through: list message/page_id,
   whitespace page_id, `javascript:` link and IG image_url,
   dict caption all sent. Now judged, zero calls on garbage;
   IG image_url https only, no userinfo.
5. Container response id read published: `{"id": ["x"]}`
   returned `published: True` with repr id. Only a real id
   value publishes now.
6. Secret shape: list resolver crashed `dict()`, list token
   repr-sent, list page_id repr identity. Secrets cleaned;
   garbage reads not-connected with the human guidance.
7. Vendor error container message repr-leaked into the
   human error; string code "190" unrecognized. Code/message
   cleaned.
8. Social queue: non-dict ledger rows crashed list/due/
   cancel; dict space_id repr-became identity and was
   stored; platform/time errors repr-echoed input. Bad rows
   skipped on read (ledger not rewritten), container space
   reads empty and hits the space gate, errors generic.

Residuals: stored bad rows are not rewritten/deleted
(deleting data needs Hughes approval); dict draft rows
missing `scheduled_at` keep the old due-surface KeyError
(dual-engine parity surface); per-platform posters beyond
Meta are still not wired and refuse honestly
(`poster_not_wired_yet`); nothing is connected until
Hughes authorizes his own accounts.

Verification: guard `tests/test_social_check_20261226.py`
red 6 then green 6; regression chat-connect + dual social
queue + Meta adapter class 17 passed (`--noconftest` under
host load, CI terminal is the proof). Not verified: CI
terminal, full conftest suite, resident old tree, real
social accounts.

## Residual batch b (2026-12-26)

Probed first, then fixed (guard
`tests/test_social_check_b_20261226.py` red 6, green 6;
regression prior social + dual queue 11 passed,
chat-connect + meta-check 10 passed, `--noconftest`
under host load, CI terminal is the proof):

1. `__eq__`-always-true draft_id impersonated any draft in
   request-publish/cancel and rode into the approval
   payload. Draft ids are judged exact strings now.
2. Stored garbage rows rode through: container platform /
   dict text with a token field entered the approval
   payload, extra token fields listed verbatim. Read rows
   are whitelist-cleaned (`soc_draft_row`); request-publish
   refuses corrupt platform/text/time without transitioning.
3. Container status crashed request/cancel/due
   (unhashable); missing `scheduled_at` KeyErrored due.
   Both judged fail-closed now.
4. Container ledger path crashed TypeError; judged.
5. Meta link with an out-of-range port was sent; URL port
   and backslash judged. Exploding secret values crashed
   deepcopy; credential read fails closed empty. `None`
   optionals (page/ig id, link, caption) use defaults.

Residuals unchanged: stored bad rows not rewritten/deleted
(Hughes approval), per-platform posters beyond Meta refuse
honestly, real accounts unverified until Hughes authorizes.

## Residual batch c (2026-12-27)
Guard tests/test_social_check_c_20261227.py red 6 green 6;
regression social 18 + Meta 9 passed (--noconftest, CI
terminal is proof). Sole authority social_value extended,
contract shapes delegate failure_value. Fixed: envelope
container repr/secret + unbounded space; build unhashable
method/bare params crash + secret params into IPC; unwrap
non-mapping crash + container error repr + refusal params
crash; transport/sidecar exception echo, non-callable and
malformed outcome crash; soc_url bad-IPv6 bare ValueError;
soc_error_code huge-digit crash; registry order unbounded.
Residuals: stored bad rows not deleted (Hughes approved,
backup+list+CI-green round), posters beyond Meta refuse
honestly, real accounts/CI/full conftest/resident/Windows/
real sidecar unverified.

## Residual batch d (2026-12-27)
Guard tests/test_social_check_d_20261227.py red 7 green 7;
regression social b/c/d + caption 23 passed, social first
batch + Meta two batches 15 passed (--noconftest under
host load, CI terminal is proof); ruff F,E9 clean. Sole
authority social_value extended (verdict index/indices/
text_len). Fixed: evil dict-subclass rows/secret hooks
crash+secret echo, unbounded/nested secret dict,
token_env="PATH" fake-connected from ambient env,
duplicate registry ids listed twice, id ".."/query
injection into Graph paths, ledger duplicate "drafts"
keys silently overwriting + extra top-level api_key
riding load/save + unbounded ledger read, tampered
verdict indices/index (-1/bool/cross-space) leaking or
cancelling other spaces' drafts and request-publish
payload carrying other space text, verdict text_len
garbage slicing/crashing, evil str/container time and
store-path hooks, NUL store path.
Residuals: stored bad rows not deleted (Hughes approved,
backup+list+CI-green round), posters beyond Meta refuse
honestly, real accounts/CI/full conftest/resident/
Windows/real sidecar unverified.
