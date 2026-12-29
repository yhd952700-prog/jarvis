# Zulip audit (queue 123) — 2026-12-29

Object: zulip/zulip, topic-based team chat, about 26k stars
(queue snapshot). Licence verified from public sources: Apache
License 2.0; NOTICE copyright 2012-2015 Dropbox, Inc.,
2015-2021 Kandra Labs, Inc., and contributors; third-party
works under their own licences (docs/THIRDPARTY). Code may be
used directly with notices retained. This batch learned design
only, copied no code, installed/ran/cloned nothing, touched no
real account. Trade is only one job Jarvis does, not a core.

## Three piles
- Already stronger: approval gate / external always asks,
  Space isolation, no default model, spend caps, telemetry
  off by default, localhost binding, message branch judgement,
  owner sees incoming messages and auto-reply basis.
- Missing and worth learning (landed): topic message routing
  judgement `chat_value.judged_topic_message_route /
  topic_message_may_route`, sole authority — message binds a
  named Space + topic, no topic no broadcast, wildcard topic
  refused, non-member sender refused, mentions only notify
  Space members, external send still needs approval, edit /
  delete history must be kept, garbage reads None and never
  routes.
- Not learning: whole Zulip as a second chat authority,
  account/login wall, mobile app wholesale, cloud hosting.
- Registered triggers: topic rename/move judgement, unread
  mention digest judgement, stream subscription admission,
  message edit-window judgement, pending real chat wiring.

## Verification
Guard red ImportError first, then green 5; narrow regression
zulip + xerj 10 passed (`--noconftest` labelled, CI decides
final state); ruff F,E9 clean. Blind draw: wildcard topic and
outsider mention refused by name (guard covered).
Seven hats self-mockery: a judgement brick, not chat; paying
customer will not pay for it; wild dog can see no real topic
chat runs for the owner yet. Promise: real backend estimate
2026-12-31 to 2027-01-02 stays on the wall, this batch does
not repay it.
Unverified: CI final state, full conftest, real chat wiring,
Windows real machine, upstream runtime, Hughes visual check.
