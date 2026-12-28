# Flag check b 20261227

Scope: switch residual shadow/exact shapes; flag-check,
flag-sweep, bool-check a-c, feature-check judged surfaces
not redone; probe temp only, all hit.

Defects fixed (sole canonical word env_parse.truthy_in /
bool_value.judged_bool_word; word tables unchanged, no
sidecar dependency added):
1. Require/disable switches read shadow true as garbage:
   JARVIS_REQUIRE_EXECUTOR_FENCE did not refuse un-fenced
   serving, JARVIS_SANDBOX_ENFORCE did not arm fail-closed,
   OTEL_SDK_DISABLED still exported spans, explicit
   JARVIS_HTTP_DOCS=false fell through to APP_ENV=development
   docs-on. All converged to truthy_in; APP_ENV likewise.
2. Opt-in switches disagreed with env_flag on shadow
   spellings (remote recovery, restore new master key,
   DBOS durable, skill-draft auto, simulated execution x2
   tables, data downgrade, OpenClaw model-tools/tool-execute,
   plugin auto_start config). Converged, dead tables deleted.
   Exact opt-in tables in secret_value/shell_value are
   intentional fail-closed and were not widened.
3. Feature identity (feature_value): NFD/NFC and NBSP
   spellings were two flag/Space/subject identities;
   CGJ/VS/tag/noncharacter/Zl/Zp/pure-combining names
   stored; space-split secrets rode. Now NFC + Zs fold,
   invisible/noncharacter rejected, visible substance
   required, compact secret judged; ZWNJ/ZWJ names retained.

Guard tests/test_flag_check_b_20261227.py red 4 -> green 4;
narrow regression flag/bool/feature/plugin/startup-guard
54 passed / 1 red stash-baseline same red (AUDIT_DB_PATH
under --noconftest, high load labelled, CI terminal).
Stored bad rows read-judged, not rewritten/deleted
(Hughes deletion batch: backup+list+CI-green round).
Unverified: CI terminal, full conftest, resident old
tree, Windows real machine, real accounts.
