# Activation check b 2026-12-27

Scope: activation residual faces. First batch bound
verify/consume, issuance state, role judging, the plugin gate
and the translate result; invite a-d and plugin a-d judged
code shapes, links, limiter and registry shapes. Probes in
temp dirs only, proven before fixing.

## True defects fixed
1. An evil-eq stored account status passed the
   `in (pending, active)` tuple test and activated a
   garbage-status account. Judgement is exact-string only in
   the sole authority `invite_value.activation_status_allowed`
   (verify/consume/issue/self-register initial status;
   set_account_status exact too).
2. An evil dict subclass forged the verified-activation stamp
   via `get()`, so a bare consume activated. Stamps are an
   exact dict only.
3. Verify-then-exhaust: wrong guesses after a good verify
   spent the attempt cap yet consume still activated. A wrong
   guess now clears the stamp and consume re-checks the cap.
4. Gateway plugin activation returned HTTP 200 success-shaped
   bodies for FAILED, garbage-dict, other-plugin and evil-eq
   results, raw error text riding. Success is only this
   plugin really ACTIVE (`plugin_value.activation_result_ok`,
   sole authority); failure is a neutral 503, success error
   is cleared.
5. Translate skipped activation when `info.status` was
   evil-eq and used a stale instance; kernel
   activate/deactivate/list-active read evil-eq status as
   ACTIVE (deactivate could crash on `.value`). Exact
   `is PluginStatus.ACTIVE` on those faces; translate load
   failure is neutral text.

## Verification
Guard red 3 (+translate case corrected) -> green 4; with
first batch 9 passed. Narrow regression invite a/b/c/d +
plugin a/b/c/d guards: 39 passed (`--noconftest` under load,
AUDIT_DB_PATH to tmp, terminal state is CI). Ruff F,E9 clean.
Premerge script not in sparse tree, not run (honest).

Residual: verified stamp is process-local (restart requires
re-verify, fail-closed). Stored bad rows cleaned/skipped on
read, never rewritten or deleted here (Hughes approved
deletion; backup + list + CI-green round required).
Unverified: CI terminal, full conftest, resident old tree,
Windows real machine, real account/plugin activation.
