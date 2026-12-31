# CODEC-CHECK 20261227

Scope: base64_codec authority + text_decode dual adapter
envelope/build/unwrap/client/sidecar/judge + verdict backfill.
JSON codec (json-check), llm-json parsing (parse-check), atomic
JSON, upgrade marker and the TS judgement core not redone.
Probes temp-only, all hit.

Defects fixed (sole authority `src/common/codec_value.py`,
envelope/params/error delegate `failure_value`):
1. `b64_decode(None)` decoded the text "None"; int/container
   stringified; unicode whitespace silently stripped contrary
   to the ASCII contract. Now exact text/bytes only, ASCII
   whitespace only, garbage binascii.Error; encode exact
   bytes/bytearray only.
2. Container Space repr (secret) into IPC envelope, unhashable
   method crash, bare/secret params riding, non-mapping
   response/error crash with container error repr, transport/
   sidecar exception echo, missing sidecar outcome KeyError.
   Now all judged fail-closed, neutral errors, secret keys
   dropped, fixed refusal messages per known reason.
3. Verdict backfill unjudged: return_empty for nonempty,
   return_text after failed decode (returned None), garbage
   action fallthrough, extra secret keys. Now only the exact
   TS verdict consistent with staged facts crosses (all phases).

Guard red 4 -> green 4. Narrow regression guard+encoding
sweep/sweep2+dual text-decode+charset equivalence 39 passed /
1 red (venv missing nh3, untouched surface), --noconftest
labelled under load, terminal state by CI.
Residual: stock bad rows not rewritten/deleted. Unverified:
CI terminal, full conftest, resident old tree, Windows,
real account.
