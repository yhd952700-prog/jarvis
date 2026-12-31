# Expiry check e (2026-12-27)

Residual stored-ISO expiry faces: create faces cap their TTL,
but stored-row read faces accepted a year-2126 stamp as a live,
effectively never-expiring grant, and evil str/float/datetime
subclass hooks forged expiry stamps. Judgement stays with the
sole authority `src/common/expiry_value.py` (new
`iso_expiry_or_none`: exact bounded str, `iso_time` parsing,
timezone contract per caller, bounded ahead-of-now window;
past stamps stay judged).

1. Invite link (`gateway/a2a`): create caps `ttl_days` at 90;
   a stored `expires_at` 100 years out read valid, an evil str
   subclass forged it via `__str__`. Now judged within 90 days.
2. Activation code (`invite_value` + identity `is_expired`):
   issue caps TTL at 30 days; far-future stored stamp read a
   live code. Now judged within 30 days (naive-UTC contract
   kept), garbage/far reads expired.
3. Temporary permission (`permission_center`): far-future
   `expires_at` validated and read not-expired forever;
   container input echoed its repr (secret included) in the
   error. Now exact str, ten-year ceiling, neutral error;
   stored far/evil/container rows read expired.
4. API key expiry (`security/api_keys`): evil float subclass
   `__float__` forged 36500 days from 1, datetime subclass
   `timestamp()` forged the stamp, datetime face had no cap.
   Now exact number/datetime, same 36500-day ceiling;
   serialize/parse created/expiry exact types.
5. Scheduler host lease (precheck + acquire + status):
   far-future stored lease read busy forever. Now judged
   within the 10-year duration ceiling against the instance
   clock; corrupt/far rows read expired and can be taken over.
6. `expiry_value` helpers themselves: `license_expiry` evil
   str `strip()` forged a 2999 licence, `today_or_none` /
   notice-days accepted subclasses, `fresh_within` inf TTL
   kept an ancient approval fresh. All exact/judged now.

Guards `tests/test_expiry_check_e_20261227.py` red 6 -> green 6.
Narrow regression (temp-extracted, `--noconftest` high load,
CI terminal): expiry a/c/d + invite b/c + permission-expires +
host-lease 42 passed; expiry-b collection env red (missing
`error_types`, pre-existing sparse), host-lease takeover race
red reproduced on clean baseline stash, one temp-path artifact.
Ruff F,E9 clean; premerge script not in sparse tree.
Residual: stored bad rows read-face cleaned only, not
rewritten/deleted (Hughes approved deletion, needs
backup+list+CI-green round). Unverified: CI terminal, full
conftest, resident old tree, Windows real machine, real
accounts/invites.
