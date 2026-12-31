# Rocket.Chat audit (queue 124, 2026-12-29)

Object: RocketChat/Rocket.Chat, about 46k stars (queue snapshot),
self-hosted team chat + omnichannel customer conversations.
Licence: MIT outside `ee/` and `apps/meteor/ee/`; those
directories are Rocket.Chat Enterprise Edition, production use
needs a subscription -- learned from design only, never taken.
This batch copied no code, installed nothing, ran nothing,
cloned nothing, touched no real account. Trade is only one job
Jarvis does, not a core.

## Three piles
- Already stronger: approval gate / outbound always asks, Space
  isolation, no default model, spend caps, telemetry default
  off, localhost binding, no owner login wall, message-branch
  judgement, per-Bot message policy.
- Missing and worth learning (landed): omnichannel routing --
  website/WhatsApp/SMS/email/Telegram customer conversations
  routed to named departments/agents. Landed
  `chat_value.judged_omnichannel_conversation /
  omnichannel_conversation_may_route` sole authority, stricter
  than upstream: owner must see incoming, reply basis must be
  visible, auto-reply only with owner rules and a pause switch,
  external send needs approval, department/agent must be named,
  Space bound, garbage reads None and never routes.
- Not learning: whole Meteor/MongoDB chat as second console
  authority, ee/ enterprise code, Matrix federation premium
  module as default surface, Apps-Engine marketplace whole
  package, E2EE rooms that blind search/audit/Bots by default.
- Registered triggers: federation peer admission, E2EE room
  claim, omnichannel department hours/queue judgement, message
  audit export judgement -- pending real messaging wiring.

## Seven hats / self-mockery / promise / blind draw
Owner-double cannot use a judgement to answer a customer;
opponent author ships real omnichannel; evidence judge accepts
guard green only, not connection; maintainer in a year inherits
another judgement brick; red team notes hidden-incoming refusal;
paying customer pays nothing for this; wild dog sees no install.
Promise: real messaging wiring rechecked at backend cutover,
estimate 2026-12-31 to 2027-01-02 on the wall, this batch does
not repay it. Blind draw: garbage source/flags/department all
read None, guard-covered.

## Mockery (60 methods, every completion, incl. working method)
Method 2: theirs routes real customer chats today, Jarvis
repaid a judgement, real messaging not wired to owner's day.
Method 1: about 46k stars MIT core vs CI red / real backend not
connected / Windows unverified / no formal package / Release
zero -- old four all owed. Working method: audit judgements
pile into a mountain, claim format wrong once and self-fixed,
ci-watch report still owed. Method 23: theirs installs and
runs, Jarvis download points at air. Method 29: customer chat
same level as booking flights, chatting, trade -- none truly
connected.

## Verification / unverified
Guard red ImportError then green 5; narrow regression
rocketchat+assistant-ui+langbot 14 passed (`--noconftest`
labelled, terminal state is CI's); ruff F,E9 clean. Sparse tree
missing src/ai breaks channel/chat-check collection, existing
environment issue not this batch. Unverified: licence original
verbatim, CI terminal, full conftest, real messaging wiring,
Windows real machine, upstream runtime, Hughes visual check.
