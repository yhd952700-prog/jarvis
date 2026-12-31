# Karpathy-skills audit (queue 136, 2026-12-29)

Object: multica-ai/andrej-karpathy-skills, about 240k stars
(queue snapshot). One short CLAUDE.md of four coding-agent
behaviour rules (think before coding, simplicity first, surgical
changes, goal-driven execution), same text as a skill and a Cursor
rule. Author Jiayuan Zhang (forrestchang), derived from Andrej
Karpathy's January 2026 post; Karpathy is not a contributor.
Licence: MIT stated in README/plugin manifest per public sources;
no separate LICENSE file in the repo, so no text copied, design
only learned. Not installed, not run, not cloned. Trade is only
one job Jarvis does, not a core.

## Three piles
- Already stronger: approval gate/outbound always asks, Space
  isolation, no default model, spend caps, telemetry off,
  localhost binding, continuous-testing law, dispatch anti-
  collision claims, CAS merge discipline.
- Missing and worth learning (landed): coding-task discipline
  admission `agent_value.judged_coding_discipline/
  coding_task_may_start`, sole authority. Assumptions stated,
  major ambiguity asked of the owner, no unrequested features,
  speculative abstraction bounded, surgical bounded scope,
  verifiable success criteria plus verification plan, garbage
  reads None and never starts.
- Not learning: the file verbatim as a second instruction
  authority, caution-over-speed as a blanket brake on trivial
  work, plugin marketplace install path, brand/name borrowing.
- Registered triggers: assumption-log format, diff-size budget
  per task class, goal-criteria template registry, awaiting
  real coding-loop wiring.

## Verification
Guard red ImportError then green 5; narrow regression
karpathy+t3code+leaflet 15 passed (--noconftest labelled, final
state is CI's); ruff F,E9 clean. Blind draw seed136: scope 200
start, 201 refused, bogus ambiguity None.
Unverified: LICENSE file (none in repo), CI terminal, full
conftest, real coding-loop wiring, Windows real machine,
upstream runtime, Hughes visual check.

## Seven hats / self-mockery / promise
Owner-double: a judgement is not a working coding loop.
Opponent-author: 240k stars for 65 lines; Jarvis has hundreds
of journals and no installable product. Evidence judge: guard
green only. Maintainer-in-a-year: another judgement to wire or
delete. Red team: garbage never starts, tested. Paying customer:
will not pay for a judgement. Wild dog: can tell nothing shipped.
Promise: real wiring follows the real-backend switch; estimate
2026-12-31 to 2027-01-02 on the wall, unchanged, this batch does
not count as repayment.

## Mockery (60 methods, every completion, incl. working method)
Method 2: theirs is 65 lines the whole world actually uses;
Jarvis landed a judgement about discipline while its own lines
pile judgement bricks. Method 1: about 240k stars, drop the file
in and it works, against CI red / real backend not connected /
Windows unverified / no formal package / Release zero, old four
all owed. Working method: audit judgements stack into a mountain
impersonating progress, claim format wrong once and fixed by the
worker, ci-watch report still owed. Method 23: theirs downloads
and runs, Jarvis downloads air. Method 29: coding discipline and
booking flights, chatting, trade are the same level of job, none
truly wired.
