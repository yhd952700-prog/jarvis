# CONFIG-CHECK-F 20261228

Scope: config residual shadow/edge/split-secret/numeric shapes in
the sole authority `src/common/config_value.py`. Config-check
a-e, env-check, yaml-check judged faces not redone. Probe first
(temp dir only), defects evidenced. Shape/edge judgement
delegates to `principal_names`, split/encoded secret to
`distill_value.secret_shaped`, env bidi to
`env_value.env_text_unsafe`; no local tables.

Defects fixed:
1. Key second identities: padded/edge/injection/encoded keys
   (` enabled `, `.enabled`, `(enabled)`, `enabled,`,
   `../enabled`, `%65nabled`, `&#101;nabled`, `conin$`,
   `alice:ads.txt`, `a..b`, `enabled;rm`, fullwidth spelling)
   rode `key_or_none` and stored mappings beside the canonical
   key. Now refused; `ai_provider_type`,
   `jarvis.memory.search`, `llama3:8b`, `café`, `_id`, `a/b`
   keep.
2. Shadow duplicates: fullwidth/homoglyph duplicate keys rode
   stored mappings and JSON config beside the canonical
   setting; shadow entries double-listed. Now stored read
   face drops the shadow spelling (first wins), JSON file
   rejects whole like an exact duplicate, entries dedupe.
   Mere case variants keep (ConfigManager upper env name
   beside its lower alias).
3. Stored entries garbage prefix: 1000 garbage rows hid every
   real entry. Now bounded scan collects judged entries to
   the cap.
4. Split/encoded secret (`s,k-...`, `&#115;k-...`) rode
   config keys and label text. Now refused; ordinary prose
   (`100% coverage`, `fish & chips`) keeps. Secret-shaped
   VALUES in mappings/env still preserved (provider keys).
5. Numeric truncation: giant int / `1e400` leaf in a mapping
   silently dropped, presenting a truncated config as
   complete (list face already refused whole); `-0.0` rode
   raw; int key beside its string spelling was a second
   identity. Now plain numeric garbage refuses whole,
   `-0.0` normalizes, int/string key dedupes first-wins.
6. Env line bidi: single-line env text rode bidi/format
   dressing the entries face already dropped. Now the line
   face refuses via `env_text_unsafe`; whole-text keeps
   per-row dropping, a single leading BOM strips.

Guards: tests/test_config_check_f_20261228.py red 6 -> green 6.
Narrow regression config c/d/e/f + yaml a/b 35 passed;
config-f + dotenv-equivalence + env-check + config c/d/e
70 passed (`--noconftest`, high load; config-b 6 red and
settings-e 1 red are sparse-tree missing sidecar baseline,
terminal state CI). Ruff F,E9 clean. Premerge script not in
sparse tree, not run. Tests zero deleted.
Deployment: edge/padded/injection/fullwidth config keys and
shadow-duplicate JSON keys now refuse/drop; keys containing
`;|<>?#,` drop from stored mappings; giant/non-finite
numeric leaves refuse the whole mapping/JSON file.
Stock bad rows read-cleaned only, not rewritten/deleted
(Hughes approved deletion: backup+list+CI-green round).
Unverified: CI terminal, full conftest, resident old tree,
Windows real machine, real account/provider.
