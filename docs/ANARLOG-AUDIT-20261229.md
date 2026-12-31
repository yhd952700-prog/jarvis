# Anarlog audit 2026-12-29 (queue 88)

Object: fastrepl/anarlog, ~1.5万星, local-first AI meeting
notepad (bot-free device audio, local SQLite, BYOK, Rust/GPUI,
Granola alternative). Licence: MIT community layer verified
(repo LICENSING.md path boundary); enterprise/ is commercial
and not taken. Design learned, no code copied, nothing
installed/run, no real meeting touched. Trade is one job
among many, not singled out.

## Three piles
- Already stronger: approval gate / outbound always asks,
  Space isolation, no default model, spend caps, telemetry
  default off, owner sees incoming/auto-reply basis, locked
  console shape, no owner login wall, local-first storage.
- Missing and worth learning (landed): meeting-capture
  admission judgement sole authority in
  src/common/note_value.py judged_meeting_capture /
  meeting_capture_may_start: participant consent required,
  bot joining the call refused as the private mode, session
  called local-private only when storage + transcription +
  summary are all local (the two providers chosen
  separately), any cloud face named capture_cloud_disclosed,
  garbage reads None and never captures.
- Not learning: whole Rust/GPUI app as second console,
  enterprise/ commercial components, hosted sync default,
  template/marketplace whole-pack.
- Registered triggers: capture consent record judgement,
  transcript-to-note provenance, markdown export admission,
  diarization speaker naming, retention/deletion judgement.
  Pending real meeting wiring.

## Verification
Guard red first (ImportError) then green; narrow regression
anarlog+langbot-guard 10 passed (--noconftest labelled,
terminal per CI). note-check collection fails in sparse
worktree (src.calendar_ledger not checked out), not run.
Ruff F,E9 clean. Unverified: CI terminal, full conftest,
real capture/transcription, their runtime, Windows real
machine, Hughes visual check.
