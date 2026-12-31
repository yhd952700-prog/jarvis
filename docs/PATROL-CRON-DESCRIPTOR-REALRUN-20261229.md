# Patrol cron-descriptor real-run 2026-12-29 (takeover34)

- Library: cron-descriptor 2.3.27, MIT (LICENSE original read
  in isolated venv wheel: Copyright (c) 2016 Adam Schubert).
  No prior direct dependency, src had zero cron_descriptor
  imports and no cron-to-human description authority existed;
  croniter only validates/matches/computes next fire.
- Single exit: `src/common/cron_describe.py` --
  `describe_cron(expr, locale="zh_CN")` plus
  `supported_locales()` (32 shipped locales). Fail-closed:
  expression first passes the existing `cron_value` shape
  authority (cron-descriptor alone would describe minute 61),
  unknown locale reads None instead of silent English.
  Validity/matching/next-fire stay croniter; no dual
  authority. anyascii (ISC, LICENSE read) rejected this round:
  transliteration overlaps slugify/pinyin/kana narrower
  authorities and ships 2.6M of tables.
- Evidence: isolated venv real install/run (zh_CN/en_US/zh_TW
  descriptions, Sunday 0 and 7 both Sunday); guard red
  (module missing) -> green 3 passed `--noconftest`; blind
  draw seed20261229, 50 random valid expressions across
  locales match direct library output, 6 invalid refused;
  ruff F,E9 clean. Neighbour jaconv guard not run: not in
  this isolated venv, labelled honestly.
- Lock same batch: pyproject direct dependency + `uv lock`
  Added cron-descriptor v2.3.27 + `uv lock --check` ok +
  requirements.txt regenerated per header command,
  cron-descriptor==2.3.27 in, package-level only this added
  (babel/typing-extensions already in tree, via-comment drift).
- OWED half-finished, not repaid: daily/workbench entry not
  wired, SBOM regen owed, CI terminal / full conftest /
  Windows real machine / Hughes visual unverified.
