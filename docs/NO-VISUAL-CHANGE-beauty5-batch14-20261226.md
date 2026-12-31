# NO-VISUAL-CHANGE beauty5 batch14 2026-12-26
Fixed-name rebuild + dual-end re-shoot only; no shape, layout or
copy change. Rebuilt from integration 74f742235 via
ui2-clean/build-standalone.py: 9,261,754B md5 9dd0ecf1,
byte-identical to the batch10 fixed name (no ui2-clean/frontend/
ui2-workbench source changed since batch10), fixed name replaced
with the rebuilt file. sync-workbench --check OK (dual entry
c63f6a92, assets 101, manifest/icons/sw consistent).
Dual-end screenshots (fullreg crawl both, skip-sweep, 40 shots):
desktop 20 states unique 238 nav 24/24, mobile unique 230
nav 26/26, errors 0, overflow 0, navfail [], baseline delta 0
both ends (enum-3). Empty states re-inspected: three zones,
connect-local-backend strip and + key unchanged both ends.
Guard pins build determinism, source-sha stamp and baseline
surfaces.
visual-baseline scenes not updated; CI Frontend Gates is final judge.
