# CREDENTIAL-CHECK-J 20261228

Scope: credential residual shapes not covered by credential a-i,
vault/auth/key/secret. Probe first in temp dirs with fake values;
sole authority `src/common/credential_value.py` (non-ASCII
namespace delegates grant/principal, leet reserved delegates
retention, labelled PII delegates redaction/privacy/retention,
PII keys delegate redaction). 24 rivals mockery stays on per
Hughes until it flips to 变态真狠.

Defects fixed:
1. Non-ASCII namespace identity (`human密alice` / `role😀alice` /
   `agent€carol`) and leet reserved placeholders (`nu11` /
   `n0ne` / `undef1ned` / `gl0bal_legacy`) rode principal/vault/
   permissions beside the bare identity. Now refused;
   `alice密bob`/café/`llama3:8b`/bare email keep.
2. Labelled PII / synonym-secret / leet-sensitive identity
   (`身份证号-<number>` / `magic_link-<value>` /
   `credit-score-750` / `取件码-<code>` / `passw0rd` /
   `s3cret` / `t0ken`) rode principal/vault. Now refused;
   bare topic/prose (`magic_link`, `token_count`, `author`,
   `password-manager`, `身份证号`, `credit score`, `my key!`) keep.
3. PII keys (`voter_id` / `credit_score` / `身份证号` /
   `alarm_code`, nested too) rode the imported credential
   record beside the sensitive keys already stripped. Now
   dropped; known identity fields `name`/`username` and
   `author`/`note` keep.
4. `1`-shadow duplicate keys (`enab1ed`/`1abel`/`pr1ncipal`
   beside `enabled`/`label`/`principal`) double-stored in
   record/plain body/JSON/auto-login payload. Now one identity
   (both l/i folds), whole shape refuses.
5. Wrapped/variant/labelled data-dir segments (`[alice]` /
   `alice•bob` / `身份证号-<number>` / `magic_link-<value>`)
   rode beside the bare segment. Now refused;
   `password-manager`/café segments keep.
6. `os.environ.__getitem__('PROVIDER_KEY')` provider reads
   were not raised. Now scanned like get/pop/setdefault.

Verification: guard `tests/test_credential_check_j_20261228.py`
red 6 -> green 6; credential all batches 50 passed, adjacent
vault-j/auth-k/key-j/secret-i 22 passed (`--noconftest` under
load, terminal state per CI); ruff F,E9 clean; premerge script
not in sparse tree, stated honestly; tests zero deletion.

Residual: stock bad rows not rewritten/deleted (Hughes approved
deletion, needs backup + list + CI-green round; this line
deleted no data). Deployment: above spellings now refused/
dropped. Unverified: CI terminal state, full conftest,
resident old tree, Windows real machine, real accounts/keys.
