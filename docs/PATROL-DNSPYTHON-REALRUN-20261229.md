# Patrol dnspython real-run 2026-12-29 (takeover25)

- Library: dnspython 2.9.2, ISC (LICENSE original read in wheel:
  Copyright (C) Dnspython Contributors). Already a transitive
  dependency in uv.lock/requirements; src had zero `dns` imports.
- Single exit: `src/common/dns_name.py` -- DNS name normalization
  (absolute, lowercase, fail-closed on empty/wildcard/whitespace/
  non-ASCII/empty-or-overlong labels) and record-type code<->name.
  Offline only, never resolves/queries. IDN stays `idna_host.py`,
  public suffix stays `domain_suffix.py`; rejected schwifty this
  round because IBAN judgement already has a sole authority in
  `src/common/redaction.py` (dual-authority risk).
- Evidence: isolated venv real install/run; guard red
  (module missing) -> green 3 passed `--noconftest`; blind draw
  seed20261229 50 random names + 10 record types round-trip;
  ruff F,E9 clean. Neighbour cbor2 guard could not run in
  tools-venv (cbor2 not installed there), noted honestly.
- Lock same batch: pyproject direct dependency + uv.lock +
  requirements.txt regenerated in this batch.
- OWED half-finished, not repaid: daily/workbench entry not
  wired, SBOM regen owed, CI terminal / full conftest / Windows
  real machine / Hughes visual unverified.
