# Invite check d 2026-12-27

Scope: invite residual faces after a/b (activation shapes) and
c (invite-link atomicity under the invite lock). Probes in temp
dirs only, proven before fixing.

## True defects fixed
1. Stale whole-state saves clobbered invites (c residual): every
   other a2a writer load-modify-saves the same file without the
   invite lock, so a settings save loaded before a redeem/create
   resurrected the redeemed one-time link (status back to valid)
   and deleted the newly created invite. `save_state` now holds
   the invite lock and merges the invite table with disk on every
   save: union of keys, a used row always wins, judged-expired
   rows drop (create already prunes them), a legacy plaintext key
   whose digest row exists stays migrated, garbage rows are
   preserved (stock deletion is a listed batch), and a garbage
   caller invites value cannot wipe the disk table. The stale
   writer's own section still lands.
2. `invite_value` accepted subclasses: a str subclass
   `__format__` hook rode into the generated code prefix, an
   `encode` hook rode into hash keys / stored hashes, and an int
   subclass `__lt__`/`__gt__` hook bypassed the activation
   attempt cap and account counters (999 read as within cap 5).
   All judgements are exact-type now, garbage caps read
   exhausted/zero.
3. The one-time-code hash key was unbounded (10M chars accepted);
   now exact str capped at 4096 chars, garbage refuses the hash.

Paired fixture fixes: token-c and a2a-interconnect invite rows
used a 2999 expiry, which expiry-check-e (90-day stored-stamp
cap) now reads invalid; fixtures use a live 7-day expiry. No
assertions weakened, no tests deleted.

## Verification
Guard `tests/test_invite_check_d_20261227.py` red 5 -> green 5.
Narrow regression invite a/b/c/d + token-c: 24 passed / 1
failed before the fixture fix (2999 expiry, above), then
token-c + invite-d + a2a interconnect: 40 passed / 1 failed
(same fixture), both fixed fixtures re-run green 2 passed
(--noconftest under load, terminal state is CI). Ruff F,E9
clean on touched files.

Residual: other a2a sections (settings/notices/etc.) can still
clobber each other via stale whole-state saves; only the invite
table (one-time security state) merges. Stored bad rows
cleaned/skipped on read, never rewritten/deleted here
(Hughes-approved deletion needs backup+list+CI-green round).
Unverified: CI terminal, full conftest, resident old tree,
Windows real machine, real account invite.
