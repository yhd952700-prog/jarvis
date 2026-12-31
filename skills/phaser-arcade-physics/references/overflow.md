hing while a key is held** → Arcade applies drag only on an axis with zero
  acceleration; set acceleration to 0 when input stops.
- **Colliders multiply and the game slows down** → `collider`/`overlap` was called in
  `update`, adding a new one every frame. Register once in `create`; disable with
  `collider.active = false`.
- **The pool stops handing out bullets** → members were hidden but never disabled, so they
  still count as active. Recycle with `disableBody(true, true)`.

## References

- Read [`references/bodies-and-collision.md`](references/bodies-and-collision.md) when tuning
  drag, bounce or max velocity, shaping hitboxes with `setSize`/`setCircle`/`setOffset`,
  filtering pairs with collision categories or a process callback, reading `touching` vs
  `blocked`, or listening for `worldbounds` events.

## Related skills

- `phaser-core`: game config, scenes, loader and cameras.
- `platformer`: coyote time, jump buffering, variable jump height and level structure.
- `physics-tuning`: engine-neutral feel, timestep, tunnelling and jitter.
- `level-design`: the tile and platform layouts these bodies collide with.

## Version notes

Last verified: 2026-12-14 against Phaser 4.3.0. The moving-platform, tilemap-overlap and
group-default gotchas were run in 4.3.0 on 2026-12-27.

- 4.3 can separate group collisions in a different order. For simultaneous pickups, collect
  unique pairs, then resolve ties by a stable game ID if the order changes the outcome.
  Group factories now honor the config passed alongside existing children. Recheck inherited
  body settings. The new Matter resting thresholds have no effect on Arcade.
- Checked in the v4.3.0 source: `arcade.fps` defaults to 60 and `fixedStep` to true; bodies,
  static bodies and static groups start in category 1 with mask 1; a dynamic group's mask is
  `2147483647` (bits 0–30), so the 32nd category `nextCategory()` allows (bit 31) is outside
  it; drag applies only at zero acceleration.
- Sources: [Arcade World.js](https://github.com/phaserjs/phaser/blob/v4.3.0/src/physics/arcade/World.js),
  [Arcade Body.js](https://github.com/phaserjs/phaser/blob/v4.3.0/src/physics/arcade/Body.js),
  [4.3 changes](https://github.com/phaserjs/phaser/releases/tag/v4.3.0),
  `npm view phaser dist-tags`.
