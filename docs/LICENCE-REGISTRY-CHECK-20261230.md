# Licence/SBOM registry light check 2026-12-30 (line11)

Grep-only narrow check at integration f5e7cddba, no test suite run.

- compliance/LICENSE-INVENTORY.json: count 348, registered true 348, registered false 0
- compliance/LICENSE-INVENTORY.md: 348 items, unregistered 0
- docs/compliance/sbom-cyclonedx.json: library components 1111
- oss-registry.yaml: 545 entries; used yes 169, partial 17, guarded 36, no 223, other 13

Unregistered: 0. Registry used=no 223 remains owed wiring/deletion review, not cancelled by this check.

## Recheck registry3 (integration 83dbeb742)

- oss-registry.yaml: components 427 (used no 210, yes 166, guarded 34,
  partial 17) + non_python_components 121 (used no 13); total used=no
  210 + 13 = 223, confirming the earlier count with its breakdown.
- src/ import scan: used=no components with a real import: 0.
- Guard hole fixed: tests/test_oss_registry_used_field.py scanner only
  matched import/from lines and missed dynamic imports such as
  importlib.import_module("win32api") in src/desktop/tray.py, so a
  used=no component referenced only dynamically would false-green.
  Scanner now also captures import_module/__import__ string literals,
  pinned by a synthetic-text meta test (red before, green after).
- used=no 223 wiring/deletion review remains owed, not cancelled.

## Recheck registry4 (integration 4b5da3347)

- oss-registry.yaml: components 429 (used no 209, yes 169, guarded 34,
  partial 17) + non_python_components 121 (used no 13); total used=no
  209 + 13 = 222 (wiring123 wired textile/fountain-parser, so the
  earlier 223 dropped by one; stale 223 above is superseded).
- Guard hole fixed: tests/test_oss_registry_used_field.py zero-reference
  assertion only scanned components, so the 13 non_python used=no items
  (pyobjc family, qtpy, tomlkit, ...) were never checked and a real
  import of any of them would false-green. Assertion now covers both
  sections, pinned by a meta test (red NameError before, green after).
  Current src/ scan: all 222 used=no truly unreferenced.
- used=no 222 wiring/deletion review remains owed, not cancelled.
