# Patrol takeover87 semver real run (2026-12-30)

- Global trending sweep 2026-12-30: GitHub AI trending candidates
  seen (agent-sprite-forge, Horizon, Agent-Reach, raea, RAGFlow,
  hermes-agent, agent-wechat, NOCA, orca, Argus); none installed
  this batch (large apps / account-bound / overlap / offensive
  security), recorded as sweep evidence, not as given to Jarvis.
  New ten-thousand-star projects truly given this batch: 0, owed.
- Given this batch: semver 3.2.2 BSD-3-Clause (LICENSE.txt read,
  Copyright 2013 Konstantine Rybnikov), isolated target real
  install/run, direct dependency. Single exit
  `src/common/semver_compare.py` SemVer 2.0.0 parse/compare sole
  authority; PEP 440 stays with packaging, no dual authority.
- Rejected this batch: pathspec (MPL-2.0 restricted), pyparsing
  (overlaps lark grammar authority), attrs (overlaps pydantic).
- Pitfalls blocked at exit: ValueError crash on non-strict input;
  leading v / partial 1.2 / leading zeros / whitespace rejected,
  never silently normalised; build metadata ignored for
  precedence; garbage returns None never a guessed ordering.
- Guard `tests/test_patrol_semver.py` red (module missing) then
  2 passed (--noconftest, isolated semver 3.2.2); blind draw 200
  generated versions bad0; ruff F,E9 clean.
- Same-batch: pyproject/uv.lock/requirements/NOTICE/oss-registry/
  LICENSE-INVENTORY 373 items unregistered 0/SBOM regenerated,
  both --check rc0.
- Half-finished owed: daily/frontend entry not connected, public
  sync + CI green belong to line1, true-backend click not closed.
