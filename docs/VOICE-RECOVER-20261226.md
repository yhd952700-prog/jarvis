# Voice-sweep recovery check 2026-12-26

- Question: speech-sweep noted voice-sweep commit `092c82e08` was not in
  integration ancestry; was the batch lost to a CAS overwrite?
- Answer: the commit object was overwritten, the content was not lost.
  Dual331-A noticed the skip and cherry-picked the batch back as
  `92b720731` (same subject, same 5 files, same 262 insertions).
- Verified 2026-12-26: `92b720731` is an ancestor of
  `integration/jarvis-2.0`; all five files
  (`src/common/voice_value.py`, `src/voice/providers.py`,
  `src/voice/session.py`, `src/voice/turns.py`,
  `tests/test_voice_sweep_20261226.py`) are blob-identical between
  `092c82e08` and `92b720731`. Current integration `session.py` differs
  only because the later speech sweep touched it.
- No re-apply needed; re-applying would duplicate the authority.
- Lesson: CAS update-ref must verify the expected old head still
  contains the previous batch before advancing; a skipped batch is
  recovered by cherry-pick with blob-identity proof, as done here.
