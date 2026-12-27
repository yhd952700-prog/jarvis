# SPEECH-CHECK 2026-12-27

Speech-family dual-engine contract adapters residual shapes
(speech value / stt / tts / voice translate / voice turns /
voice value / vad judgement envelope/build/unwrap/client/
sidecar/judge). Speech numeric judgements (speech-sweep),
voice shapes (voice-check-b), briefing-speech (brief-check),
audio/subtitle not redone; TS cores untouched; stock bad
rows not rewritten/deleted.

Probe-proven defects, all seven adapters: container space
secret repr into the IPC envelope, unhashable method crash,
unknown method echo, bare-string params crash, secret-named
params rode, huge space rode, non-mapping response/error
crashed unwrap while container error name/message rode repr,
garbage envelope touched the sidecar, non-mapping sidecar
outcome crashed, transport/sidecar exceptions echoed raw.

Fix: judgement extended in the sole authority
`src/common/speech_value.py` (`judged_speech_space/method/
params`, `speech_error_parts`, delegating `failure_value`);
all seven adapters wired, typed TS refusals keep reason with
judged params, garbage fails closed with zero sidecar touch,
exceptions keep only the type name.

Guards `tests/test_speech_check_20261227.py` red 21 -> green
21; regression speech-sweep + seven dual-engine suites +
brief-check 79 passed (`--noconftest` high-load label, CI
terminal is proof); ruff F,E9 clean.

Unverified: CI terminal, full conftest, resident old tree,
real sidecar judgement, Windows real machine, real mic/TTS.
