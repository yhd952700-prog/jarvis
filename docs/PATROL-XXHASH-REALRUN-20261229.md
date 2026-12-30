# Patrol xxhash real-run 2026-12-29 (line 6 takeover17)

- Direction check: no xxhash dep/exit registered; cryptographic file
  hashing is Go SHA-256 (`src/common/file_hash.py`), msgpack is binary
  serialization -- fast non-crypto fingerprinting had no authority.
- Mature code direct use: xxhash 4.1.0, BSD-2-Clause, LICENSE original
  read in wheel dist-info (Copyright (c) 2014-2026, Yue Du).
- Single exit `src/common/fast_hash.py` (fast_hash64/fast_hash128,
  fail-closed None, seed validated) + pyproject direct dependency +
  NOTICE.md. Library layer true connection; daily entry not connected,
  not repayment of old four. Lock/SBOM regeneration owed merge coordinator.
- Real run: isolated venv install, known vectors hello/Chinese match,
  guard red (module missing) -> green, blind draw seed20261229.
- Unverified: CI terminal, full conftest, Windows, Hughes visual, daily entry.
