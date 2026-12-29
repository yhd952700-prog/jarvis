# last30days-skill audit (queue 141, 2026-12-29)

Object: mvanhorn/last30days-skill, ~88.6k stars (2026-12-29
snapshot; queue snapshot ~78k), agent skill researching a topic
across Reddit/X/YouTube/TikTok/Hacker News/Polymarket/GitHub/web
over the last 30 days, ranked by engagement (upvotes/likes/
money), grounded brief with citations, local SQLite research.db.
Licence MIT (repo LICENSE, multi-source verified; verbatim not
read). Design only, no code copied, not installed/run/cloned,
no real accounts. Trade is only one job, not a core.

## Three piles
- Already stronger: approval gate/outbound always asks, Space
  isolation, no default model, spend caps, telemetry off,
  localhost binding, research source/citation shapes
  (research_value), skill-pack admission (queue 134).
- Missing, worth learning (landed): recent-signal research
  admission `research_value.judged_recent_signal_research/
  recent_signal_research_may_run` sole authority — named Space,
  bounded topic, window 1..30 days, 1..12 unique registered
  sources, engagement ranking labelled a signal never truth,
  browser cookies never read (upstream can read them for X),
  credentialed sources only via owner-approved API, external
  re-ranking outbound only with owner approval (upstream may
  send research to a reasoning provider with keys present),
  citations shown, garbage None never runs.
- Not learning: whole skill as second research authority,
  browser-cookie login, silent external re-rank with ambient
  keys, engagement score as truth/editorial rank, unpinned
  npx install, local research.db as second memory authority.
- Registered triggers: source registry generation, engagement
  score provenance, dedupe across sources, brief freshness
  stamp, per-source rate/spend bounds — when real recent
  research wires up.

## Seven hats / promise / blind draw
Owner-double: cannot use a judgement to research anything.
Opponent-author: engagement ranking is their product; ours is
a gate. Evidence judge: guard green only. Maintainer-in-a-year:
source registry will rot, triggers registered. Red team:
cookie read + ambient-key outbound are the holes, both refused.
Paying customer: won't pay for a gate. Wild dog: sees no brief.
Promise: real wiring with backend switch, estimate
2026-12-31..2027-01-02 on wall, this batch is not repayment.
Blind draw: window 1 research, 13 sources refuse_too_many,
unknown credential mode refused.

## Mockery (60 methods, incl. working method)
Method 2: theirs researches the live internet for ~89k-star
users today; Jarvis landed a gate, owner still cannot ask
"what changed this month" and get a cited brief. Method 1:
MIT install-and-run vs CI red / real backend not connected /
Windows unverified / no formal package / Release zero — old
four all owed. Working method: another judgement brick on the
pile, claim format, merge queue, ci-watch report still owed.
Method 23: theirs npx-runs, Jarvis download is air. Method 29:
recent research, flights, chatting, trade — same level, none
truly wired.

Unverified: LICENSE verbatim, CI terminal, full conftest
(--noconftest labelled; research-check guard collection fails
in sparse tree missing src.ai, pre-existing), real research
wiring, Windows, Hughes check.
