# Patrol takeover85 radon real run (2026-12-30)

- radon 6.0.1 MIT (LICENSE read, Copyright (c) 2012-2017 Michele
  Lacchia), isolated target real install/run, direct dependency.
- Single exit `src/common/code_complexity.py` cyclomatic complexity
  sole authority; transitive mando (MIT, registered), colorama, six.
- Pitfalls measured upstream, blocked at exit: `cc_visit` raises
  SyntaxError on broken source, returns [] for empty/module code;
  exit pre-validates with `ast.parse`, returns None on garbage,
  never a partial list.
- Guard `tests/test_patrol_radon.py` red (module missing) then
  green 2 passed (`--noconftest` labelled, isolated radon 6.0.1);
  blind draw 200 generated functions complexity exact, bad 0.
- Same-batch: pyproject/uv.lock/requirements/NOTICE/oss-registry/
  LICENSE-INVENTORY 370 items unregistered 0/SBOM 1133 components,
  both `--check` rc0.
- Half-finished owed: daily/frontend entry not connected, public
  sync + CI green belong to line1, true-backend click not closed.
