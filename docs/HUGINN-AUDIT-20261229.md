# Huginn audit 20261229 (queue 63, ~50.9k stars)
LICENSE original verified MIT (Copyright (c) 2013, Andrew Cantino (Iteration Labs, LLC)); direct code use allowed with notice; this batch design only, no code copied. Static LICENSE/README only, temp clone cleaned, no install/run/accounts. Trade is only one job Jarvis does, not a core; audited vs general automation/event core. 60-method mockery.

## Three piles
- Already stronger: approval gate/outbound ask, Space isolation, no default model, spend caps, egress consent named recipients, dispatch anti-collision claims. Their agents act on your behalf by wiring; Jarvis outbound still asks.
- Missing, learned (landed): event propagation judgement. `automation_value.judged_event_propagation/event_may_propagate` sole authority: same-Space fresh node under 16 hops propagates; cross-Space, visited-node loop, and hop-limit refused; garbage (bool/string hop, variant node spelling) reads None, never propagates.
- Not learning: whole Rails agent graph as second automation authority, agent catalogue/gems wholesale, arbitrary JavaScript agents on server by default, location tracking default surface, posting/SMS/phone agents without approval gate.
- Trigger registry: peak/gap stream detection judgement, digest schedule judgement, webhook receiver admission judgement, event retention/expiry judgement — pending real event wiring.

## Mockery repayment (60 methods, point by point)
1. [method2 function] Their agents watch RSS/IMAP/webhooks/MQTT and act today; Jarvis propagation judgement landed this batch, real event wiring still owed.
2. [method1 millimetre] ~50.9k stars, 22 releases, Docker one container runs; Jarvis CI red, all-green link owed weeks.
3. [method23 install] Theirs installs and runs since 2013; Jarvis formal package none, Release zero, Windows unverified.
4. [method30 claim vs reality] "True backend" workbench data lives in browser; theirs is a real web+worker+DB system.
5. [method41 life] They track weather and warn rain tomorrow; Jarvis weather/life rows still literal zero in finished file.

## Verification
Guard red ImportError then green 4; narrow +freefall 8 passed (--noconftest labelled, CI terminal authoritative); ruff F,E9 clean. Unverified: CI terminal, full conftest, real event graph/accounts, Windows, upstream runtime, Hughes visual.
