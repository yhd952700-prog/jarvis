# Attachment check b (2026-12-27)

Residual surfaces after attachment-check (chat backfill + email
meta) and chat-check-d (stored rows): attachment_value exact /
secret / traversal shapes, email verdict exactness, and the
Brevo mail-attachment write face. Probes temp-only, all hit
before fixing. Judgement stays in the sole authority
`src/common/attachment_value.py` (secret shape delegated to
`redaction.contains_secret`); mail name judgement delegates to
it too.

## Defects fixed

1. Chat path/name/display: `../../etc/passwd`, absolute and
   drive paths, secret-shaped path segments/names/display
   names, `..`/slash names and duplicate paths rode into chat
   history. Now judged at the authority; display falls back to
   `attachment`.
2. Email meta: secret-shaped filename rode into the refill row
   (mailbox). Now unselected; staging cap 100 unchanged
   (existing contract).
3. Email verdict: evil `__eq__` values claimed equality with
   the expected verdict. Exact shapes are checked before any
   equality.
4. Mail attachments: evil list read fake-empty, evil dict
   crashed echoing secret, secret/`..` names passed, aggregate
   content was 20 x 20M chars unbounded, and numeric-IP host
   spellings (decimal/octal/hex loopback, `localhost.`) plus
   fragment secrets bypassed the private-host refusal for the
   provider-fetched URL. Exact containers, aggregate 20M cap,
   host/fragment judgement.

## Verification

Guard `tests/test_attachment_check_b_20261227.py` red 6 ->
green 6. Narrow regression guard + chat-check-d 9 passed
(`--noconftest`, high load labelled; terminal state is CI).
Prior attachment guard combined run 14 passed / 1 red was the
over-cap contract since reverted to the existing cap-100
staging; rerun alone timed out in TS-judge tests under load.
Ruff F,E9 clean.

Residual: stock bad rows are cleaned on read, not rewritten or
deleted (Hughes-approved deletion needs backup + list + a
CI-green round; no data deleted here). Unverified: CI
terminal state, full conftest suite, resident old tree,
Windows real machine, real account/mail/provider fetch.
