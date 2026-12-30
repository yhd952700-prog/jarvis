# Patrol pygments real-run 2026-12-29 (takeover35)

- Library: pygments 2.21.1, BSD-2-Clause (LICENSE original
  read in isolated venv wheel: Copyright (c) 2006-2022 by
  the respective authors). No prior direct dependency (in
  lock as transitive only), src had zero pygments imports
  and no syntax-highlight tokenisation authority existed.
- Single exit: `src/common/code_highlight.py` --
  `tokenize_code(code, language="python")` returns
  (token-type, text) pairs, `supported_languages()` lists
  600 primary lexer aliases. Tokens only, never HTML, so no
  escaping decision is smuggled in. Fail-closed:
  non-str/oversized code and blank/unknown language read
  None, never a guessed language. `ensurenl`/`stripnl` off
  so token texts rejoin to the input verbatim (blind-caught:
  defaults add/strip a trailing newline). Markdown
  structure/rendering stays markdown-it-py; no dual
  authority. Rejected this round: tinytag (MIT, LICENSE
  read; audio tags already audio_value/TS music.metadata),
  mistune (BSD-3-Clause, LICENSE read; markdown-it-py
  already renders), watchdog (watchfiles already watches).
- Evidence: isolated venv real install/run (Python/JS with
  Chinese comments, alias py == python); guard red (module
  missing) -> green 3 passed `--noconftest`; blind draw
  seed20261229, 50 random snippets across 10 languages
  rejoin verbatim, 5 invalid languages refused; ruff F,E9
  clean.
- Lock same batch: pyproject direct dependency + `uv lock`
  + `uv lock --check` ok + requirements.txt regenerated per
  header command (see journal for package-level diff).
- OWED half-finished, not repaid: daily/workbench entry not
  wired, SBOM regen owed, CI terminal / full conftest /
  Windows real machine / Hughes visual unverified.
