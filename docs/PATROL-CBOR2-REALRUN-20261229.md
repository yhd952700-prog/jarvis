# Patrol real-run: cbor2 (2026-12-29, takeover24)

- Library: cbor2 6.3.0, MIT (LICENSE original read from wheel,
  Copyright (c) 2016 Alex Grönholm). Direct dependency in
  pyproject.toml, NOTICE entry added, uv.lock + requirements.txt
  regenerated in the same batch.
- Direction check: no prior direct dependency or exit, `src/` had
  zero CBOR code. MessagePack stays with `msgpack_codec`, JSON with
  `json_codec` — CBOR (RFC 8949) is a different format, no dual
  authority. Rejected this round: zhconv 1.4.3 (GPLv2+) and
  lunardate 0.3.1 (GPL-3.0-or-later), licence originals read.
- Single exit: `src/common/cbor_codec.py` (`cbor_pack` /
  `cbor_unpack`), strict exact round-trip types only
  (None/bool/int/float/str/bytes/list/dict with str keys),
  tagged/rich types and corrupt bytes fail closed to None,
  caller byte cap enforced both ways.
- Evidence: isolated venv real install/run; guard
  `tests/test_patrol_cbor2.py` red (module missing) then green
  3 passed, + tldextract neighbour 6 passed (`--noconftest`
  labelled, CI terminal unverified); ruff F,E9 clean; blind draw
  seed20261229, 50 random nested values round-trip exact.
- Owed (half-finished, not repaid): daily/workbench entry not
  wired, SBOM regeneration owed, CI terminal / full conftest /
  Windows real machine / Hughes visual unverified.
