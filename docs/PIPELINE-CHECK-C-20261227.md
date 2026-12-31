# PIPELINE-CHECK-C 20261227
Scope: pipeline residual consistency shapes (pipeline a
base/builder, b bodies, source-c shadow judged, not redone).
Probe first (temp only), all proven. Sole authority
src/common/pipeline_value.py (history/context-map/result
verdict added there, base delegates).
Fixes:
1. Result fake success: completed>total, completed<total on
   COMPLETED, error/warning counts hiding context errors,
   post-construction tamper (error_count=False), RUNNING/
   IDLE neither success nor failed. Now counts reconcile
   with context, inconsistent completed reads FAILED, and
   success/failed re-judge on read.
2. Context maps: evil dict subclass get fabricated variable
   values, fullwidth variable key hid beside canonical,
   stage_history deduped legitimate repeats, unbounded
   error/warning scans. Now exact-dict canonical-key copies
   (hooks never run), history keeps repeats bounded.
3. Generator stage marked COMPLETED before any item was
   consumed; iteration errors escaped raw secret text. Now
   completed/marked only on exhaustion, iteration errors
   PipelineError type-name only, teardown in finally.
4. Ghost predecessor refs silently filtered from topo order
   (DAG shape rewritten); tampered entry/exit invented
   ghosts; tampered successor string substring-matched in
   connect. Now refs judged whole fail-closed, entry/exit
   recomputed in run, connect validates edge lists.
Guard tests/test_pipeline_check_c_20261227.py red5->green5.
Residual: stock bad rows not rewritten/deleted (Hughes
approved deletion needs backup+list+CI-green round).
Unverified: CI terminal, full conftest, resident, Windows.
