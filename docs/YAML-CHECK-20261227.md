# YAML-CHECK 20261227

Scope: YAML config-parse residual face (gateway/plugin/embedding
config, config_manager, logging, roster, contract spec, pipelines,
dataguard). Skill frontmatter (frontmatter-check) and config shapes
(config-check-c) not redone. Probe first, defects evidenced.

Judgement sole authority: `src/common/yaml_value.py` (bounded read,
SafeLoader/CSafeLoader, alias + duplicate-key rejection, node/depth
caps, neutral errors, environment-name judgement). All `safe_load`
call sites in src/ now route through it (grep zero outside comments).

Defects fixed:
1. APP_ENV traversal: gateway + plugin built `config/{APP_ENV}.yaml`
   unsanitised (`../../evil` read outside config dir); embedding had
   its own copy. Now one `environment_name` judgement, garbage reads
   development; app_cfg environment judged too.
2. Alias expansion + duplicate keys: every safe_load site accepted
   anchors (billion-laughs surface; frontmatter already rejected)
   and duplicate keys last-wins (probe: auto_start true->false
   silently). Now both rejected fail-closed everywhere.
3. Unbounded reads: read_text whole-file at all sites. Now stat-first
   bounded (1MiB config, 4MiB roster, 16MiB contract spec).
4. config_manager silently ignored `*.yaml` (glob was yml+json only).
   Now yml+yaml+json, judged parse.
5. Pipelines from_config/from_yaml/from_json crashed AttributeError
   on non-mapping/bare-string stages, name 123 accepted, unknown
   stage type echoed. Now judged shapes, neutral errors.
6. Dataguard echoed parser messages (file content incl. secrets) into
   the report and whole-read unbounded. Now neutral detail, bounded.
7. Contract status: non-mapping spec / duplicate paths read
   available via crash-or-last-wins; paths non-dict len(). Now judged
   mapping, paths dict-only. Real openapi.yaml verified available
   (1135 operations / 971 paths).

Guards: tests/test_yaml_check_20261227.py red 5 -> green 7
(--noconftest, high load). Regression yaml+config-check-c 13 passed.
Ruff F,E9 clean. Stock bad rows not rewritten/deleted (Hughes
approved deletion: backup+list+CI-green round).
Unverified: CI terminal, full conftest, resident old tree, shipped
config/*.yaml in full tree (sparse tree has no config/), Windows
real machine, real account.
