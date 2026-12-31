# VALIDATION-CHECK-B 20261228

Residual shadow/evil shapes in sole authority `src/common/validation_value.py`
(first batch 20261226 + glob-check-d judged surfaces not redone; probe in
temp dir first, all hit):

1. `judged_text` accepted str subclasses (evil hooks ride downstream);
   `judged_enabled` garbage default (`"false"`) rode through. Now exact
   str / exact bool default, TypeError otherwise.
2. `program_basename` missed Windows/shadow aliases: `del.exe.` trailing
   dot, `del.exe:ads`, fullwidth `ｄｅｌ．ｅｘｅ`, Cyrillic homoglyph
   `dеl.exe` read non-delete in big-action classification. Now shadow-fold
   (delegates `principal_names.shadow_fold_text`) + canonical + ADS/trailing
   strip; `.msi` preserved.
3. `dangerous_flag` invisible-char and en/em-dash spellings read clean.
   Now shadow tokens fail closed, dashes canonicalise.
4. `protected_basename_hit` path-carrying basename/protected entries and
   Windows 8.3 alias (`MASTER~1.KEY`) read clean. Now component-wise,
   8.3 stem+ext match hits.

Guards `tests/test_validation_check_b_20261228.py` red 4 -> green 4.
Narrow regression: guard only in sparse tree (`--noconftest`, high load
labelled; terminal proof CI). Ruff F,E9 clean. Premerge script absent in
sparse tree, not run (honest). Tests zero deleted.
Residual: stored bad rows not rewritten/deleted (Hughes approved deletion
needs backup+list+CI-green round). Unverified: CI terminal, full
conftest, resident old tree, Windows real machine.
