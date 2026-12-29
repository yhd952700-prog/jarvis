# obsidian-skills audit 20261229 (queue 142, takeover)

Object: obsidianmd/obsidian-skills, ~55k stars (queue snapshot),
official Agent Skills teaching agents Obsidian open formats:
obsidian-markdown (wikilinks/embeds/callouts/properties),
obsidian-bases (.base views/filters/formulas), json-canvas
(.canvas nodes/edges/groups), obsidian-cli, obsidian-headless,
defuddle (web page to clean Markdown), knap (templates).
Licence MIT, Copyright (c) 2026 Steph Ango (@kepano), standard
MIT text reproduced in public sources and verified; usable
directly with attribution. Design learned only; no skill text
copied, not installed/run/cloned, no real account/vault
touched. Boundaries: Obsidian app is proprietary and the
obsidian-headless npm package is UNLICENSED needing paid
Sync/Publish — neither taken; paid paths need Hughes approval.
Trade is just one job Jarvis does, not a singled-out core.

## Three piles
- Already stronger: approval gate/outbound always asks, Space
  isolation, no default model, spend caps, telemetry off by
  default, localhost binding, no owner login wall, skill
  catalogue Chinese-first + truly-run verification, external
  skill-pack admission judgement (queue 134).
- Missing and worth learning (landed): vault file-format write
  admission `note_value.judged_vault_file_write/
  vault_file_may_write` sole authority (vault_value.py is the
  secret-vault authority, a different face; checked first, no
  dual-write). Stricter than instructions-only skills: writes
  only inside a named Space-bound vault, format registered
  (obsidian_markdown/obsidian_bases/json_canvas), wikilink/
  embed targets resolved (dangling/unchecked named-refused),
  frontmatter properties preserved (never silently dropped),
  canvas edges/bases formulas structure-checked before write,
  rename/move/delete/bulk_edit owner-approved, delete/bulk
  need a backup point, web-extract/template content treated
  as data not instructions, garbage reads None, never writes.
- Not learning: whole skill pack as second skill-catalogue
  authority, floating `npx skills add` unpinned install,
  UNLICENSED headless binary, paid Sync/Publish default path,
  proprietary app as second notes authority, CLI driving a
  running desktop app without owner-visible approval.
- Registered triggers: per-format round-trip fidelity proof
  (parse-write-parse identical), wikilink rename propagation
  judgement, canvas layout budget, bases formula sandbox
  judgement, template-render data admission, pending real
  vault wiring.

## Verification
Guard red (collection ImportError) then green 6; narrow
regression obsidian-skills+anarlog+codegraph 15 passed
(--noconftest labelled, terminal state by CI); ruff F,E9
clean. test_note_check/mattpocock guards fail collection in
sparse tree (missing src.calendar_ledger/principal_names),
pre-existing environment issue, not this batch. Blind draw:
canvas write admitted, dangling link and unchecked structure
named-refused, garbage format None, approved delete with
backup admitted. Unverified: CI terminal, full conftest,
real vault wiring, Windows real machine, upstream runtime,
Hughes visual check.

## Seven hats / self-mockery / promise
Owner-eyes: owner cannot open a vault in Jarvis today.
Opponent author: official skills stop agents corrupting real
vaults; Jarvis landed a judgement, no vault. Evidence judge:
guard green is not wiring. Maintainer-in-a-year: one more
judgement brick to keep. Red team: dangling-link write is
silent corruption, now named-refused. Paying customer: will
not pay for a judgement. Wild dog: can see nothing installed.
Promise: real backend estimate 2026-12-31 to 2027-01-02 stays
on the wall; this batch does not count as repayment.

## Mockery (60 methods, incl. working methods)
Method 2: their seven official skills really teach agents to
edit real vaults without corrupting them; Jarvis judgement
repaid this batch, real vault not connected to owner daily
life. Method 1: ~55k stars MIT install-and-works against CI
red / real backend not connected / Windows unverified / no
formal package / Release zero — old four all owed. Working
methods: first line stopped on probing an old tree and left
only a journal, takeover adds one more judgement brick to the
mountain, claim format wrong once, ci-watch report still
owed. Method 23: they download and run, Jarvis download
clicks air. Method 29: notes/vault work same level as
booking flights, chatting, trade — none truly connected.
