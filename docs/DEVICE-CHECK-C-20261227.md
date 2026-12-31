# DEVICE-CHECK-C 2026-12-27

Residual device surfaces after device-check (registry/connection/
cross-device/sessions) and device-check-b (LAN-access/trust).
Probe-proven in temp dirs only; judgement stays with the sole
authority `src/common/device_value.py` (secret shape delegates
to `redaction.contains_secret`, bounded no-symlink file read to
`remote_value.bounded_text_file_or_none`, strict JSON to
`atomic_value.strict_json_loads`).

## Defects fixed
1. Evil subclass hooks in device_value: secret_hash/audit/
   id-list/collection/enum/dt accepted or crashed echoing
   secret; secret/bidi text rode audit/principal/entity/urls.
   Now exact types, secret/bidi rejected, enum only real Enum,
   dt only exact datetime/date.
2. Duplicate revoked tombstone ignored by register_relay_device
   (first live row revived, token issue path). Any revoked
   match now wins. Evil relay id / hash encode hooks rejected;
   judged relay id stored.
3. Registry store: unbounded read, duplicate-key last-wins,
   extra secret keys preserved and re-saved, symlink followed.
   Now bounded strict JSON, only pairing_codes/devices survive,
   symlink/oversized isolated, legacy + relay store same,
   rows/tokens capped.
4. Connection bindings: evil list fabricated bindings,
   unbounded O(n^2) dedup, evil-eq "jarvis" validated,
   evil-eq connection_state faked online. Now judged_bindings
   (exact, cap 256), exact validate, exact state label,
   garbage rows never block transitions.
5. Relay secret file: weak "x" authenticated, symlink target
   overwritten. Now strong-secret judgement (rotate weak),
   bounded no-symlink read, atomic replace in place.
   Root-principal property hooks crashed token issue; now
   instance-dict read, exact nodes capped. Rate-limit history
   tamper shapes cleaned.
6. Cross-device bind/unbind: stored bindings shape normalized
   via judged_bindings, cap 256, agent id judged, notified
   list cleaned (bare string never char-split).

## Verification
Guard `tests/test_device_check_c_guards.py` red 6 -> green 6.
Narrow regression device a/b/c + pairing + lan guards
31 passed (`--noconftest`, high load, CI terminal decides).
Cross-device/disconnect/revoke suites: sparse-tree missing
ui2-workbench/sidecar and avatar TTL baseline errors,
stash-baseline identical for sampled error.
Stock bad rows read-cleaned/skipped, not rewritten/deleted
(Hughes approved deletion needs backup+list+CI-green round).
Unverified: CI terminal, full conftest, resident old tree,
real device/relay, Windows real machine.
