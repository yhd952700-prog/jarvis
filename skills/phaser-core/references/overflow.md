nce is reused,
  so reset run state in `init()` and clear collections on `shutdown`.
- **HUD hidden, reset, or drawn underneath** → `start` stopped the gameplay scene; use
  `launch`. A second `launch` or `run` on a running scene restarts it, so guard with
  `isActive`. Scenes draw in scene-list order; call `bringToTop('hud')` if it was listed first.
- **Scene state read right after `start`/`launch` is stale** → scene operations are queued and
  run at the start of the next game step.
- **`No DOM Container set in game config`** from `this.add.dom()` → add
  `dom: { createContainer: true }` and a `parent` element to the game config.
- **Keys stay down after release, or Left + Right cancel out** → Phaser 3.90 to 4.3.0 skip
  keyboard events that are already `defaultPrevented`, so a host-page listener that cancels
  `keyup` leaves the key held. Check host listeners and extensions before touching movement
  code (diagnosis in the reference).
- **A Phaser 3 snippet runs but looks wrong in Phaser 4** → `preFX`/`postFX` and `BitmapMask`
  became filters (`obj.enableFilters()`, then `obj.filters.internal` / `.external`);
  `setMask()` with a `GeometryMask` works only under Canvas and under WebGL just warns (use
  `obj.filters.internal.addMask(shape)`); `setPipeline('Light2D')` became `setLighting(true)`;
  `setTintFill(c)` only logs an error, use `setTint(c).setTintMode(Phaser.TintModes.FILL)`;
  `Phaser.Math.TAU` is now 2π (use `Phaser.Math.PI_OVER_2` where v3 code meant π/2) and
  `Phaser.Math.PI2` is gone (use `TAU`); `Geom.Point` is gone (use `Phaser.Math.Vector2`).
- **A `RenderTexture` or `DynamicTexture` stays blank after `draw()` or `fill()`** → Phaser 4
  buffers drawing commands; call `rt.render()` after them (`preserve(true)` keeps the
  commands for the next `render()`).
- **Phaser 3 custom pipelines, renderer plugins, `Mesh` or `Plane` fail in Phaser 4** → the
  renderer was rebuilt; the old pipeline extension points and the `Mesh`/`Plane` objects are
  gone (4.2 adds `Mesh2D` for flat textured triangles). Port against the v4 migration guide
  instead of copying renderer internals. Canvas rendering still works but is deprecated.
- **Pixel art is blurry or shimmers** → set `pixelArt: true`; it turns off antialiasing and
  turns on `roundPixels`, which defaults to `false` in Phaser 4.
- **Black screen with no error** → no scene started, or the canvas has no size. Run
  `game.scene.dump()` in the console to list scene states.
- **`Cannot access 'BootScene' before initialization` in a one-file game** (Firefox: `can't
  access lexical declaration 'BootScene' before initialization`; Safari: `Cannot access
  uninitialized variable.`) → the config's
  `scene: [...]` lists classes declared further down, and `class` declarations are not
  hoisted. Put the scene classes above the config, or build the config after them.
- **Two canvases after hot reload or a React/Vue remount** → a second `new Phaser.Game` ran
  while the first was alive. Keep one instance and call `game.destroy(true)` on unmount; the
  teardown finishes on the next frame. Leave `noReturn` false or no new game can start.

## References

- Read [`references/scene-flow.md`](references/scene-flow.md) when a transition behaves
  unexpectedly (pause vs sleep vs stop), listeners stack up after restarts, a scene key must be
  replaced, or keys stay stuck down.

## Related skills

- `phaser-arcade-physics`: velocity, gravity, colliders, overlaps and groups.
- `game-ui-ux`: HUD and menu layout, scaling and focus rules.
- `input-systems`: rebindable, multi-device input architecture.
- `platformer`, `puzzle`, `tower-defense`: genre skills that build on Phaser.

## Version notes

Last verified: 2026-12-14 against Phaser 4.3.0.

- On 4.3 camera follow interprets lerp as the fraction per 60 Hz frame and compensates for
  elapsed time. Remove custom frame-rate compensation when migrating and compare at 30/120 Hz.
- The loader snapshots the base URL **when queuing** each file. Set it before adding files.
  Retries now back off. Wait for the scene's ready state instead of sleeping through preload.
- A timeline waits for its tweens to finish. If a transition never fires, check for an
  infinite tween. Use `chain.removeTween(tween)` to drop one tween, `chain.remove()` for
  the chain itself.
- Sources: `npm view phaser dist-tags`,
  [Phaser 4 migration guide](https://github.com/phaserjs/phaser/blob/v4.0.0/changelog/v4/4.0/MIGRATION-GUIDE.md),
  [Phaser 3 to 4 article](https://phaser.io/news/2026/04/migrating-from-phaser-3-to-phaser-4-what-you-need-to-know),
  [4.3 migration notes](https://github.com/phaserjs/phaser/blob/v4.3.0/changelog/v4/4.3/CHANGELOG-v4.3.0.md),
  [DataManager](https://github.com/phaserjs/phaser/blob/v4.3.0/src/data/DataManager.js).
