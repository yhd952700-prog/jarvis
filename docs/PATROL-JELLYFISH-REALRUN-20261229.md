# Patrol jellyfish real-run 2026-12-29 (takeover22)

- Library: jellyfish 1.3.0, MIT (LICENSE original read in wheel, Copyright (c) 2015 James Turk)
- Single exit: `src/common/phonetic_code.py` `phonetic_code` (soundex/metaphone/nysiis/mrc), fail-closed None, length cap, letter required
- Direction check: no jellyfish direct dep/exit and no phonetic encoding in src before; string distance stays RapidFuzz fuzzy_match, no dual authority; more-itertools/tabulate rejected (already authority / rich text_table authority)
- Real-run: isolated venv install 1.3.0, Robert/Rupert both R163, school metaphone SXL, Smith nysiis SNAT, Catherine mrc CTHRN; empty/letter-free upstream quirks caught fail-closed
- Lock same-batch: uv.lock + requirements.txt regenerated, jellyfish direct
- OWED half-finished not repaid: daily entry not wired, SBOM regen owed, CI terminal/full conftest/Windows/Hughes visual unverified
