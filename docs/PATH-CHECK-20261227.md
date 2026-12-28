# Path check 2026-12-27

Scope: data_paths / path_glob / dot_path / path_quote residual
shapes; path_guard/redirect_guard (guard-check) judged surfaces
not redone. Probe only temp dirs, guard
tests/test_path_check_20261227.py red 5 -> green 5.

True defects fixed (sole authority src/common/path_value.py):
1. Store filename `../../evil` and absolute paths escaped the
   data/workspace root; container/None/evil/100k filenames
   crashed or rode; `workspace="false"` read as workspace;
   container env-var name silently ignored; container legacy
   default crashed. Now exact bounded relative filename only
   (no absolute/drive/backslash/`..`/empty segments), exact
   bool flag, judged env name/path, neutral ValueError, no echo.
2. Legacy migration read the old file whole unbounded and
   logged paths/exception text; container paths crashed
   migrate/effective. Now judged paths, 512MiB bounded read,
   log carries only the exception type.
3. Glob bare-string patterns split char by char into false
   protection hits; patterns=None crashed; container/evil/
   100k relpath/pattern str()-ified and read unprotected.
   Now bare string is one pattern, garbage judgement reads
   protected (fail-closed), `..` resolved lexically and
   root escape reads protected.
4. Dot-path evil dict/path hooks crashed with secret echoed;
   allow_sequence/skip_empty="false" read as set; 100k
   segments walked. Now exact bounded path, exact bool
   flags, subclass containers copied via unbound access so
   hooks never run (defaultdict missing stays unwritten).
5. Quote container ID str()-quoted into URL with secret
   riding; None read "None"; evil str rode; surrogate
   crashed echoing; 100k accepted. Now exact bounded text
   or exact int ID only, garbage neutral ValueError.

Validation: guard 5 passed; narrow regression guard+guard-check
+path pilot+quote sweep+glob/dot-path equivalence+legacy data
+upgrade data guard 151 passed (--noconftest, high load,
terminal CI authoritative); ruff F,E9 clean.
Residual: stock bad rows not rewritten/deleted (Hughes
approved deletion needs backup+list+CI-green round).
Unverified: CI terminal, full conftest, resident old tree,
Windows, real accounts.

## path-check-b 2026-12-27

Residual exact/secret/unbounded shapes; first batch not redone.
Probe only temp dirs; guard tests/test_path_check_b_20261227.py
red 5 -> green 5. Judgement sole authority path_value
(secret-shaped delegates session_value).

1. Store filename accepted Windows reserved stems (CON/NUL/
   COM1/LPT9), ADS colon, trailing dot/space aliases, illegal
   `<>:"|?*`, >255-byte components, secret-shaped and
   invisible/bidi names. Now every segment judged by new
   `component_or_none`; atomic_path delegates the alias half
   (`alias_component_or_none`, duplicate stems deleted from
   atomic_value) so existing POSIX files with glob chars stay
   reachable for cleanup.
2. quote_path_segments preserved empty segments: `//evil.com/x`
   protocol-relative host injection, `a//b`, leading/trailing
   slash. Now empty segment refused; quote empty/invisible
   refused (secret-shaped stays: bot-token API paths).
3. Glob protection bypassed by Windows alias spellings
   `data/state.db.` and `cert.pem:ads`. Relpath parts now
   alias-normalised before matching.
4. literal_glob accepted `.`/`..`/secret names and a
   traversing tail (`../../*`). Now refused; `key*` literal
   cleanup contract preserved.
5. dot_path tuple-subclass hooks crashed, and every dict step
   copied the whole mapping (200k keys). Now unbound access
   with a plain single-key/index mapping for jsonpointer;
   no whole-container copy.

Validation: guard 5 passed; narrow regression guard+path+
glob+atomic a/b/c+dot-path equivalence 96 passed / 1 red
(empty literal, fixed in-batch, rerun green) plus quote-sweep/
wcmatch 2 red = stash baseline same red (--noconftest, high
load, terminal CI authoritative); ruff F,E9 clean.
Residual: stock bad rows not rewritten/deleted (Hughes
approved deletion needs backup+list+CI-green round).
Unverified: CI terminal, full conftest, resident old tree,
Windows real machine, real accounts.

## path-check-c (2026-12-27)
Shadow/invisible/consistency residuals; first batch + b +
glob-c judged surfaces not redone. Probe temp-dir only, all hit.
Authority stays `src/common/path_value.py`.
1. Store/component: fullwidth reserved stems, homoglyph
   reserved names, filler/noncharacter, fullwidth separator/ADS
   colon, pure-punctuation stems, joiner edges rode through;
   NFD/NBSP/fullwidth were second identities. Now shadow shapes
   refuse and identities canonicalise (NFKC + Zs collapse) to
   one spelling; café/Chinese/★/Москва/hidden names keep.
2. Alias: same shadow shapes refuse without rewriting a real
   existing name; legit fullwidth punctuation keeps spelling.
3. Quote: filler/noncharacter/homoglyph/joiner-edge refuse;
   fullwidth dots fold to the encoded dot segment, fullwidth
   letters to ASCII. Secret-shaped values keep (bot-token paths).
4. Path text: invisible/filler/noncharacter refuse.
Validation: guard 4 passed (red first); narrow regression
path/glob/quote/archive 50 passed / 1 red = stash baseline same
red (ttl env), zip/preview/settings/space/restore 30 passed
(--noconftest, high load, terminal CI authoritative);
ruff F,E9 clean; premerge script not in tree, not run.
Residual: stock bad rows not rewritten/deleted (Hughes
approved deletion needs backup+list+CI-green round).
Deployment: fullwidth/NFD/NBSP store names canonicalise to one
identity; shadow reserved/pure-punctuation names refuse.
Unverified: CI terminal, full conftest, resident old tree,
Windows real machine, real accounts.
