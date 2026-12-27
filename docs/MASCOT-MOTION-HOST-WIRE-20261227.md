# Mascot motion host wire 20261227

Island side (mascot-3d merge e9f527405) already renders
`av-anim-<status>` for space members (`m.status`), notify toasts
(`t.status`) and profile (`data.status`), defaulting to idle when
absent. This batch fills the three host fields from the single
`statusOf` authority in both index entries (kept byte-identical):

1. Space members: `companySnapshot` groups members gain
   `status:statusOf(emp(id))`.
2. Notify: budget popup sends `status:statusOf(e)`; `jcNotifyToast`
   stores `status:o.status||"idle"`; `renderToasts` passes
   `status:t.status` to the notify island. Senders without an
   avatar/status stay idle, never guessed.
3. Profile: `profileSnapshot` gains `status:statusOf(e)` and its
   label now reads `STATES[statusOf(e)].n` (same authority; paused
   employees read the paused state instead of a stale raw status).

Guard: `tests/test_mascot_motion_host_wire.py` (red 3 -> green 4).

Coordination: workbench-ui exclusive held by beauty6-b53 line, not
taken; fixed-name workbench rebuild stays with the UI line. Patch
note for that line: after merging, rebuild the fixed-name file and
screenshot space members / notify toast / profile in a working and
a waiting state; local Chromium is policy-blocked here, so no
screenshot is claimed in this batch. Unverified: real browser,
Windows/GPU, Hughes visual acceptance, CI terminal state.
