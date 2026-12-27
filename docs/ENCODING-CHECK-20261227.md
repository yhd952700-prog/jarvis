# ENCODING-CHECK 20261227

Scope: encoding residual surfaces — dual-engine utf16-slice and
html-text adapters (envelope/build/unwrap/client/sidecar) plus
caller verdict backfill. Base64/text-decode (codec-check), JSON
codec (json-check), llm-json parsing (parse-check), encoding
sweeps 1/2 and the TS judgement cores were not redone. Probes
temp-only, fake transport/judge, all hit before the fix.

## True defects fixed

Judgement sole authority `src/common/encoding_value.py`;
envelope/params/error judgement delegates to `failure_value`,
TS cores untouched.

1. Container Space stringified (secret included) into the utf16
   envelope; 100k-char Space accepted. Now bounded single token,
   garbage reads `global_legacy`; explicit garbage Space in
   `build_request` refused for both adapters.
2. Unhashable method crashed both adapters; bare-string params
   crashed; secret-named params rode IPC. Now method/params
   judged, secret and unknown keys dropped, and a staged fact
   that params cleaning would truncate or reshape refuses the
   call instead of judging half a fact table.
3. Non-mapping response/error crashed unwrap; container error
   name/message reprs rode into the raised error (html refusal
   params included). Now neutral judged parts, message fixed
   per known reason (TS unknown_method/unknown_mode echo the
   supplied name, so a supplied message never rides).
4. Transport/sidecar exceptions echoed raw text; missing
   sidecar outcome crashed `KeyError`; garbage sidecar request
   reached the sidecar call. Now type-name only, bad outcome
   fail-closed, request rebuilt/judged before any sidecar call.
5. utf16 verdict backfill unjudged: range `from=-1`/`to=999`
   wrapped/clamped silently, `whole` on a slice crashed,
   garbage action/`from="x"` crashed, unknown error code echoed,
   marker `whole_prefix="false"` read truthy with `cp_to=-1`,
   extra secret keys rode. Now only exact TS plan shapes
   consistent with staged facts (mode, unit/cp bounds, exact
   bool/int, known error codes, exact key sets).
6. html verdict backfill unjudged: token indices `-1`/`999`
   wrapped/crashed, bare-string pieces crashed, `empty` verdict
   returned empty text for a nonempty document, non-mapping
   verdict crashed. Now verdict action must match the staged
   gate facts, pieces are bounded separator strings or token
   indices within the staged tree's token range, exact key sets.

## Verification

- Guard `tests/test_encoding_check_20261227.py`: red 5 -> green 5
  (`--noconftest`, high load labelled).
- Legitimate true TS paths probed: utf16 slice/marker/avoid via
  oneshot core and html extract/empty/type-gate via resident
  core all pass judgement unchanged.
- Narrow regression and CAS details in
  `JOURNAL-encoding-check-20261227.md` (programme dir).

Residual: stock bad rows read-cleaned/skipped, not rewritten or
deleted (Hughes approved deletion; needs backup + list + CI-green
round, no data deleted here). Unverified: CI terminal, full
conftest, resident old tree, Windows real machine, real account.
