# Patrol takeover80: vulture real run (2026-12-30)

- vulture 2.16 MIT (LICENSE.txt read, Copyright (c) 2012-2020
  Jendrik Seipp), isolated target install, direct dependency.
- Single exit `src/common/dead_code_scan.py`: in-memory
  {filename: source} mapping only; findings are delete-old proof
  candidates, not deletion authority.
- Pitfalls measured upstream, blocked at exit: syntax-error /
  null-byte sources silently yield no findings (fake green),
  non-str input crashes, `scavenge` on a missing path exits the
  process. Exit pre-validates with `ast.parse`, returns None on
  garbage.
- Guard `tests/test_patrol_vulture.py` red (module missing) then
  green 2 passed (`--noconftest` labelled, isolated vulture);
  blind draw 200 generated modules, dead-name sets exact, bad 0.
- Same-batch配套: pyproject / uv.lock / requirements.txt /
  NOTICE.md / oss-registry.yaml / LICENSE-INVENTORY 358 items,
  unregistered 0 / SBOM 1121 components, both `--check` rc0.
- Half-finished owed: daily/frontend entry not connected, public
  sync + CI green owed (line1), true-backend click owed.
