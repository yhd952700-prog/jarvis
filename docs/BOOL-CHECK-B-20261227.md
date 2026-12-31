# BOOL-CHECK-B 20261227

Scope: bool residual exact/secret/unbounded shapes. bool-sweep
(bool_value authority) and flag-check (garbage default, fact
bounded, truthy_in, probe/failures false words, env_flag
convergence) judged surfaces not redone. Probe temp only, all hit.

## True defects fixed
1. filter_value: parse_bool_filter garbage default "false"/
   container returned verbatim truthy; normalize evil-int __str__
   forged text, huge int crashed int->str; enum evil container/
   candidate casefold forged canonical value and error echoed
   filter text; split evil iteration/strip forged items, evil cap,
   huge comma string split whole; exact_tag evil str; time-window
   evil numeric hooks / huge int OverflowError. Now exact bounded
   shapes, bounded comma scan, neutral errors.
2. env_parse: garbage defaults returned verbatim (nan/container/
   "false"), env_hour default 99, positive-float default -5,
   clamped default nan, interval nan minimum passed, evil
   int bounds hooks, container env name crashed env_flag.
   Now exact name/default/bounds, numeric raw length-first,
   invalid env_flag name reads False, neutral warnings.
3. Account settings: stored daily_digest_enabled /
   cost_routing_enabled "false" bool()-read ON in a2a
   get/set, kernel_tools presentation and chat routing gate.
   Now bool_value sole authority on read/write (garbage write
   refused), consumers exact-True.

## Verification
Guard tests/test_bool_check_b_20261227.py red 5 -> green 5.
Narrow regression guard+flag-check+bool/filter sweeps+
filter-check-b+enum 30 passed / 1 red (sqlalchemy missing,
stash baseline same red); env deadcode suites 179 passed /
6 red (all stash baseline same). --noconftest high-load
labelled, CI terminal. Ruff F,E9 clean. Tests zero deletions.

Residual: stored bad rows read-judged, not rewritten/deleted
(Hughes deletion batch: backup+list+CI-green round).
Unverified: CI terminal, full conftest, resident old tree,
Windows real machine, real accounts.
