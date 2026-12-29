# Patrol msgpack real-run 2026-12-29 (line 6 takeover15)

- Library layer true connection, judgement 0; daily entry not connected, not repayment.
- msgpack 1.2.4, Apache-2.0 (wheel `dist-info/licenses/COPYING` original read,
  Copyright (C) 2008-2011 INADA Naoki). Isolated venv real install/run:
  Chinese/binary dict packed 46B, round-trip exact.
- Single exit `src/common/msgpack_codec.py` (`msgpack_pack` / `msgpack_unpack`,
  fail-closed None, strict str map keys, extension types rejected, input/output
  byte cap, exact round-trip types only) + pyproject direct dependency + NOTICE.md.
  Note: unpacking a packed `None` also returns None (fail-closed ambiguity,
  same convention as other single exits).
- Direction check: no msgpack dependency/exit before, no binary-serialization
  authority (`json_codec` is JSON text only); jieba rejected (search_tokens
  already the segmentation authority).
- Guard red (module missing) -> green 3 passed (`--noconftest` labelled,
  CI terminal is authority), ruff F,E9, blind draw seed 20261229.
- Lock/SBOM regeneration owed to merge coordinator.
- Unverified: CI terminal, full conftest, Windows real machine, Hughes visual,
  daily entry. Promise: daily entry with real-backend/workbench line,
  estimate 2026-12-31 to 2027-01-02 (labelled estimate, not promise).
