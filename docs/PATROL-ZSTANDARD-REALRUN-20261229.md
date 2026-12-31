# Patrol zstandard real-run 2026-12-29 (line6 takeover14)

- Direction check: no zstandard dep/exit, no zstd compression authority before; not dual authority.
- Mature code direct use: zstandard 0.26.0, BSD-3-Clause, LICENSE original read in wheel dist-info (Copyright (c) 2016, Gregory Szorc).
- Single exit `src/common/zstd_compress.py` (zstd_compress / zstd_decompress, fail-closed None, decompress requires max_output_size cap) + pyproject direct dep + NOTICE.md.
- Real run: isolated install, Chinese text 1600B -> 34B round-trip equal; guard red (module missing) -> green 3 passed --noconftest labelled; blind seed20261229 random 50 round-trips ok.
- Library layer only; daily entry not connected, not repayment. Lock/SBOM regen owed merge coordinator.
- Unverified: CI terminal, full conftest, Windows real machine, Hughes visual, daily entry.
