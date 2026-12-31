# Statistics check — 2026-12-26

Independent re-derivation of docs/BEAUTY-STAT-20261226.md
numbers against their sources on local integration 0a979d147.
No UI code, shape unchanged, nothing pushed to public repo.

## Verified

- Keep 28 groups: 8+6+7+5+2=28. Group count, not unique
  windows; the register says so itself.
- Ugly 87 items: 34+7+15+16+15=87. Source audits carry
  numbered unreasonable items up to exactly 34
  (ALL-REASONABLE), 7 (CREATE-BOT-ADVANCED), 15
  (CONNECTED), 16 (THREE-BOT-CHAT), 15 (BOT-CHAT-RIGHT).
- Owner counts in the register match the merged plan
  coverage lines exactly: 34-plan A1=2 A2=2 B=5 C=3 D=7
  E=4 F=3 G=1 H=3 I=3 J=1; connected K1=4 K2=3 K3=5 K4=3;
  three-bot T1=5 T2=3 T3=2 T4=3 T5=3; bot-chat T1=1 T5=6
  U1=6 U2=2; create 7 owned by A2.
- Each coverage set is exactly items 1..N once, no gap, no
  duplicate: 34, 15, 16 and 15 sets all machine-checked.
  Owner total 34+7+15+16+15=87, so every ugly item has
  exactly one owner and none is double-counted as an owner
  slot. Overlap verify-only rule stands.
- Batch23 weird list arithmetic: 13 classes, 8 measurable
  parts closed, 5 remain mapped into the 87, not extra.
  8+5=13.

## Caveats kept, not upgraded

- 87 items are not 87 windows; audits overlap surfaces.
- Rounds 1-4 126/126, beauty5 batches 1-28, tokens 147,
  labels 238/230 are register claims from batch checks;
  this check re-derived counts and ownership only, it did
  not re-click the UI.
- Hughes visual acceptance, true model, Windows real
  machine and CI terminal remain unverified.
