- `references/effect-resolution.md`: read when writing the op interpreter, the stack or queue,
  triggers and keywords, targeting and fizzle rules, deckbuilder versus constructed structure,
  shuffle code and per-engine RNG calls, or cost curves.

Related: `godot-resources` or `unity-scriptableobjects` (card data assets), `game-ui-ux` with
`godot-ui-control` (hand layout, drag and targeting UI), `save-systems` (run and collection
saves), `game-ai` (opponent choice), `game-feel` (card hover, play and hit feedback).

## Version notes

Last verified: 2026-11-11.

- Slay the Spire Ironclad starter deck and 2-turn cycle time:
  https://slaythespire.wiki.gg/wiki/Slay_the_Spire_2:Ironclad and
  https://sts2.untapped.gg/en/articles/core-deckbuilding-concepts-in-slay-the-spire
  (the same 10-card starter in the first game and in Slay the Spire 2).
- Balatro blinds and antes: https://balatrowiki.org/w/Blinds_and_Antes.
- Hearthstone hand cap and overdraw: https://hearthstone.wiki.gg/wiki/Hand.
- Magic deck limits: Comprehensive Rules section 100.2 (https://magic.wizards.com/en/rules).
- Hypergeometric figures computed with `math.comb` (60 cards, 4 copies: 39.9% in 7, 52.8% in 10).
- Per-engine RNG calls in the reference were checked for Godot 4.7, Unity 6.3 and Phaser 4.
