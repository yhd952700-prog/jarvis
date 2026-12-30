# Patrol distro real-run 2026-12-29 (takeover20b)

- Library: distro 1.9.0, Apache-2.0 (LICENSE original read in wheel).
- Direction check: no direct dependency / no exit before; only a
  transitive dependency, src zero direct import, no hand os-release
  parser authority. platform_dirs (directories) and system_metrics
  (metrics) stay separate authorities, no dual authority.
- Single exit: `src/common/os_distro.py` (`os_distro_info`,
  `parse_os_release`), fail-closed None, bounded input.
- Real run: isolated venv install, guard red (module missing) ->
  green 3 passed `--noconftest`; blind seed20261229 50 samples ok
  (distro normalises opensuse-leap id, library semantics).
- Lock same batch: uv.lock + requirements.txt regenerated.
- OWED half-finished, not repaid: daily/workbench entry not wired,
  SBOM regen owed, CI terminal/full conftest/Windows/Hughes visual
  unverified. Judgement layer: 0. Trade is just one job.
