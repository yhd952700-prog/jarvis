# YAML-CHECK-B 20261227

Scope: YAML residual exact/secret/unbounded shapes in the sole
authority `src/common/yaml_value.py`. First batch (alias, exact
duplicate keys, bounded reads, APP_ENV traversal, pipelines,
dataguard) not redone. Probe first (temp dir), defects evidenced.

Defects fixed:
1. Semantic duplicate keys collapsed last-wins: on/yes, true/on,
   1/0x1, 1/true, ~/null, 1.0/1.00 all constructed one dict entry
   because only exact-string key markers were compared. Mapping
   keys are now plain strings only; merge keys (<<) that injected
   entries silently are rejected with all non-plain tags.
2. Non-plain tags constructed datetime/bytes/set/tuple values
   (timestamp/binary/set/omap) downstream JSON/config consumers
   crash on; .nan/.inf rode in; a 5000-digit int crashed with a
   raw conversion-limit message. Tag whitelist map/seq/str/int/
   float/bool/null, finite floats, numeric scalars capped 64.
3. environment_name: str-subclass strip()/lower() forged
   "production" from a traversal string, a garbage default was
   returned verbatim as the config path segment, megabyte
   whitespace was strip-scanned whole. Exact str, raw length
   first, default judged the same way.
4. max_bytes garbage: evil-int cap compared False against every
   size (bound silently widened), bool/astronomical caps accepted;
   evil-str text and surrogate text crashed bare TypeError/
   UnicodeEncodeError. Exact judged cap 1..64MiB, exact text,
   neutral ValueError.
5. Secret-shaped/bidi/surrogate mapping keys rode into config;
   now rejected (secret shape delegated to session_value).
6. read_yaml_text_bounded followed symlinks (file and directory
   component) and evil PathLike __fspath__, reading arbitrary
   files as config; evil-int cap returned a truncated read.
   Exact str/Path, no symlink component, judged cap.

Guards: tests/test_yaml_check_b_20261227.py red 5 -> green 5.
Narrow regression guards+first batch 12 passed, guards+pyyaml
equivalence 22 passed (--noconftest, high load, CI terminal
unverified). Real openapi.yaml still available 1136 ops/972
paths. Ruff F,E9 clean. Stock bad rows not rewritten/deleted
(Hughes approved deletion: backup+list+CI-green round).
Unverified: CI terminal, full conftest, resident old tree,
shipped config/*.yaml in full tree, Windows real machine,
real account.
