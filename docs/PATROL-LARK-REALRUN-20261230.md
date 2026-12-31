# Patrol takeover86 lark real run (2026-12-30)

- Global trending sweep 2026-12-30: GitHub AI trending candidates
  seen (Horizon, Agent-Reach, orca, Argus, NOCA, agent-wechat);
  none installed this batch (large apps / account-bound / overlap),
  recorded as sweep evidence, not as given to Jarvis.
- Given this batch: lark 1.3.1 MIT (LICENSE read, Copyright 2017
  Erez Shinan), zero runtime dependencies, isolated target real
  install/run. Single exit `src/common/grammar_parse.py` EBNF
  grammar parsing sole authority.
- Rejected this batch: schwifty (MIT but transitive pycountry
  LGPL-2.1-only, prior LGPL-transitive rejection precedent),
  pyahocorasick (overlaps flashtext keyword authority),
  datasketch (pulls scipy, heavy).
- Pitfalls blocked at exit: UnexpectedToken crash on bad input,
  grammar %import file escape (only common.* allowed), oversize
  grammar/text/tree caps, garbage returns None never partial.
- Guard `tests/test_patrol_lark.py` red (module missing) then
  2 passed (--noconftest, isolated lark 1.3.1); blind draw 200
  generated expressions bad0; ruff F,E9 clean.
- Same-batch: pyproject/uv.lock/requirements/NOTICE/oss-registry/
  LICENSE-INVENTORY 372 items unregistered 0/SBOM 1135 components,
  both --check rc0.
- Half-finished owed: daily/frontend entry not connected, public
  sync + CI green belong to line1, true-backend click not closed.
