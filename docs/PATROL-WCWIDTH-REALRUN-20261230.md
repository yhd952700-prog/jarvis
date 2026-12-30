# Patrol takeover73 wcwidth real run 2026-12-30

wcwidth 0.9.6 MIT (LICENSE read in isolated target, Copyright
2014 Jeff Quast) promoted transitive->direct dependency.
Single exit `src/common/display_width.py`: text_width/char_width
fail-closed (control chars upstream -1 blocked, lone surrogates,
oversized, non-str -> None). Real run: 中文a=5, combining=0,
blind draw 200 exact vs upstream 0 disagreement. Guard
tests/test_patrol_wcwidth.py red (module missing) -> 2 passed
--noconftest labelled. Same batch: pyproject, uv.lock,
requirements, NOTICE, oss-registry used=yes, LICENSE-INVENTORY
351 unregistered 0 check ok, SBOM 1114 check ok. Daily/frontend
entry not connected: half-finished, owed. Not pushed public,
CI unverified.
