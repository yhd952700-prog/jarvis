# RISK-CHECK-B 20261227
Terminal command-risk residual (contract-review risk-check, threat, kernel
risk already judged, not redone). Probe first (temp only), all hit:
1. Evil str subclass strip()/lower() downgraded hardline/sensitive to
   safe in tier_requires_approval; evil tier read never_ask. Fixed:
   exact str in terminal_value risk_or_unknown/tier_or_default/
   command_text_or_none (sole authority).
2. Privilege wrappers read safe: env/command/xargs/timeout/nice/nohup/
   eval sudo, doas, pkexec. Now sensitive; timeout ls stays safe.
3. wget --post-data/--body-data and scp/rsync host: (no @) read safe.
   Now sensitive; local rsync stays safe.
4. Tampered CommandAssessment as_dict rode container fields and
   false-string scan_incomplete; safe+incomplete did not ask. Now
   judged presentation, incomplete exact True asks.
Guard tests/test_risk_check_b_20261227.py red 4 -> green 4.
Narrow regression --noconftest (high load, CI terminal unverified).
Stock bad rows not rewritten/deleted. Unverified: CI, full conftest,
resident old tree, Windows, real terminal/account.
