# Patrol takeover92: cn2an real run (2026-12-30)

- Global trending sweep 2026-12-30 (real): agent-sprite-forge /
  Decepticon / Horizon / agent-wechat / raea / RAGFlow /
  Agent-Reach / mattpocock-skills / impeccable / hermes-agent /
  NOCA / orca on the board; all large apps, account-bound,
  overlapping, or offensive-security this batch, none installed.
  New trending houses truly given: 0, admitted owed.
- Added one useful house: cn2an 0.5.24 MIT (LICENSE read,
  Copyright (c) 2017 Ailln; transitive proces MIT Copyright
  (c) 2021 Ailln registered same batch). Previously only a
  transitive lock entry, src zero direct import; now a direct
  dependency with single exit `src/common/chinese_numerals.py`
  (Chinese numerals, formal uppercase, RMB amount-in-words for
  invoices/contracts). English number words stay with inflect.
- Pitfalls measured upstream, blocked at the exit: float input
  silently truncated with a warning; RMB mode silently truncates
  past the fen digit (1234.567 -> ...伍角陆分); bool crashes;
  upstream cannot parse back some of its own RMB output
  (伍元零伍分 / 伍角 ValueError in every mode, 22/200 blind).
  Exit accepts int / plain decimal strings only, RMB at most two
  decimal places, magnitude below 10**16, garbage -> None.
- Guard `tests/test_patrol_cn2an.py` red (module missing) then
  green 3 passed (--noconftest labelled, isolated cn2an 0.5.24);
  blind draw 200 plain round-trips bad 0, RMB generation 200/200.
- Same-batch配套: pyproject / uv.lock / requirements / NOTICE /
  oss-registry / LICENSE-INVENTORY / SBOM regenerated, payload
  measurement graph imports cn2an.
- Half-finished owed: daily/frontend entry not connected, public
  sync + CI green belong to line1, true-backend click unclosed.
  Debt cancelled 0, remaining 7, old four all owed.
