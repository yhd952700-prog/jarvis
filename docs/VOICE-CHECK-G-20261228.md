# VOICE-CHECK-G 2026-12-28

Scope: voice residual namespace/alias identity, recording
filename, shadow label/text shapes. voice a/b/c/d/e/f and
speech a/b/c/d not redone. Probe temp-only first, all
defects reproduced. Judgement stays sole authority
`src/common/voice_shape_value.py`; reserved identity
delegates `approval_value._reserved_identity`, component
judgement delegates `path_value`, labels delegate
`usage_value.usage_label_or_none`. No second copy.

## Defects fixed
1. Principal namespace/alias second identity: `agent:alice`,
   `bot:alice`, `space:alice`, `human/alice`, `CON`,
   `con.txt`, `alice.`, `alice:ads`, `a/b`, `../alice`
   enrolled beside the bare identity. Now refused;
   café/Chinese/space/email names kept.
2. Space namespace/alias second bucket: same spellings rode
   gateway membership and TTS spend buckets. Now refused
   (neutral None / raise); empty/global stays unbound,
   fullwidth global stays unbound.
3. Recording filename traversal/alias: `../x.wav`, absolute
   paths, `CON.wav`, `x.wav:ads` rode to decoders and the
   cloud multipart filename. Now one component only;
   Chinese/space names keep spelling.
4. Label shadow suffixes: enclosing marks (U+20D0) and
   private-use rode every label face (voice names, providers,
   status keys) as second spellings. Now refused. Reserved
   placeholders (`null`/`none`/...) rode as voice name,
   wake source and header label; now refused/default.
5. Segment/speech secret text: secret-shaped and bidi/
   shadow segment text rode into subtitles verbatim;
   secret-shaped synthesis text rode to engines. Now
   refused; multiline road kept. Segment NaN/inf times
   refused; turn -0.0 normalised.

## Verification
Guard `tests/test_voice_check_g_20261228.py` red 5 -> green 5.
Narrow regression voice guards a-g + speech a-d: 74 passed
(`--noconftest`, high load labelled; terminal state is CI).
Ruff F,E9 clean. Premerge script not in sparse tree, not
run, stated honestly. Tests zero deleted.

## Residual / deployment
Stock bad rows skipped/refused on read, not rewritten or
deleted (Hughes approved deletion; needs backup + list +
CI-green round, not done here). Deployment: namespace/
alias principal and Space spellings, traversal recording
filenames, reserved voice/source labels and secret-shaped
segment/synthesis text are now refused. Unverified: CI
terminal state, full conftest, resident old tree, Windows
real machine, real microphone/engine/accounts.
