# CONFIG-CHECK-D 20261227

Scope: config residual face — ConfigManager tampered read faces,
env_file bounds, JSON config files, TerminalConfig backend echo,
RetentionConfig direct construction. Config-check-b/c, yaml-check,
settings-check judged faces not redone. Probe first, defects evidenced.

Judgement sole authority: `src/common/config_value.py` expanded
(plain-data judged copy/mapping, env text/entries bounds, JSON
config mapping with duplicate-key rejection).

Defects fixed:
1. Tampered `_final_config` string substring-matched `in`, None/int
   crashed contains, get_all returned the garbage itself, evil
   values crashed deepcopy echoing secrets, and `get` returned a
   live mutable alias callers could pollute. Now judged plain copy;
   garbage reads empty/default, evil entries dropped.
2. env parse: non-string crashed, 2MB value accepted unbounded.
   Now real bounded text (1MiB text / 64KiB line), bounded entries.
3. JSON config files: duplicate keys last-wins silently shadowed,
   unbounded read. Now bounded stat-first, duplicates rejected,
   non-mapping/garbage skipped (same class yaml_value rejects).
   .env file read likewise bounded.
4. TerminalConfig backend container repr echoed into the refusal.
   Now neutral refusal, no echo.
5. RetentionConfig direct construction: string/None mode crashed
   as_dict, protect="false" read unprotected, negative horizon and
   container cold root/note rode through. Now judged fail-closed
   NO_DELETE, only real bool unprotects, bounded text.

Guards: tests/test_config_check_d_20261227.py red 6 -> green 6.
Regression config-d+c+yaml+dotenv-equivalence+retention-config+
terminal-check 74 passed (--noconftest, high load; terminal state
CI). Ruff F,E9 clean (see journal). Stock bad rows read-cleaned
only, not rewritten/deleted (Hughes approved deletion: backup+
list+CI-green round).
Unverified: CI terminal, full conftest, resident old tree,
Windows real machine, real account/provider.
