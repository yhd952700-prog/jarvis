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
