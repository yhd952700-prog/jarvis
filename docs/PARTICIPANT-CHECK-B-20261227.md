# Participant check b (2026-12-27)

Residual participant faces after participant-check (secret/bidi
rows, strip-merge, continuation gate, caps): identity spelling
split one person into two participants, an empty-principal viewer
read unowned sessions, reserved names posed as participants, the
read face presented past the participant cap, and stock
responsible lists past the write cap were wiped whole.

- `human_value.judged_participant_id` sole authority: `human:`/NFC
  spellings fold via principal_names, `role:` reserved namespace
  and secret shapes refused; speaker/owner/person/responsible and
  stock rows all judge through it, stock keys continue in place.
- `session_participants`: unowned/reserved-owner records read
  empty for non-root viewers ("" == "" no longer passes).
- `clean_participant_rows` capped at MAX_PARTICIPANTS;
  `clean_responsible_rows` keeps the first 50 judged stock ids.
- `chat_value.shared_bot_name_or_none`: shared-thread participants
  fold `human:`/NFC, refuse `role:`/`__unassigned__`; create,
  append, handoff, gate and stored active_bot judge through it.

Stock bad rows are cleaned/skipped on read, never rewritten or
deleted here (Hughes-approved deletion needs backup+list+CI-green
round). Unverified: CI terminal, full conftest, resident old
tree, Windows real machine, real accounts.
