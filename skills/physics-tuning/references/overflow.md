1. Run the tunnel test with the game's fastest body and thinnest wall; it must print `ok`.
2. Run the rate probe at `--fixed-fps 30` and `--fixed-fps 144` on the player or a thrown body;
   the positions must match.
3. Grep for forces, `velocity` writes and `move_and_slide` in `_process` / `Update`; move them
   to the fixed step.
4. Replay the same scene at low and high render rates (Godot `--max-fps 30`, then
   `--disable-vsync`). Compare the actual rates. Test a fast object against a thin
   boundary and push a stack of crates. Record missed contacts, penetration or jitter.
   Separate those observations from a player’s judgment about weight.

## Gotchas

- **Jitter even with a fixed step** usually means no render interpolation: the physics and
  display rates beat against each other.
- **Godot 2D `CCD_MODE_CAST_SHAPE` did not stop tunnelling** in a 4.7.2 GodotPhysics2D test: a
  4 px circle at 600-6000 px/s crossed a 4 px wall exactly as with CCD off, while
  `CCD_MODE_CAST_RAY` stopped it every time. Use the ray mode and prove it with the tunnel test.
- **Discrete collision pushes a body out the far side** once its centre passes the middle of a
  thin wall in one step, so it tunnels even at speeds where the shapes do overlap.
- **Expecting heavier objects to fall faster.** Gravity is an acceleration; mass changes
  collision response. Shape feel with gravity scale and damping.
- **Exploding stacks and jittery joints**: extreme mass ratios (keep within about 1:10) or too
  few solver iterations.
- **Bodies that never sleep** burn CPU and twitch. Enable sleeping and check the thresholds.
- **One-sided layer setup**: A scans B but B does not scan A. Check both directions of the
  matrix.
- **Huge `dt` after a hitch** launches bodies. Clamp steps per frame (Godot
  `physics/common/max_physics_steps_per_frame`, default 8; Unity Maximum Allowed Timestep). The
  price is slow motion below `tick_rate / max_steps` FPS.
- **Teleports smear across the screen** with interpolation on. Godot: call
  `reset_physics_interpolation()` after moving the node. Unity: with interpolation on, the
  physics system owns the transform and ignores a direct `transform` write unless it is followed
  by `Physics.SyncTransforms()`; move the Rigidbody instead.
- **Feel changes after raising the tick rate**: Godot (GodotPhysics and Jolt alike) damps by
  multiplying velocity by `1 - damp * step` each tick, clamped at 0, so large damping values
  behave differently at another tick rate. Re-tune them after changing
  `physics_ticks_per_second`.
- **Raising Godot `solver_iterations` with no effect**: that setting only affects GodotPhysics3D.
  Jolt uses its own `velocity_steps` and `position_steps` (see the reference).

## References

- `references/timestep-and-ccd.md`: read when you need the accumulator loop and the clamp
  trade-off, interpolation maths and teleport resets, substepping, CCD modes per engine, solver
  iterations (including Jolt's settings), sleeping, or the stability checklist.

## Related skills

- `godot-physics`, `unity-physics`, `roblox-physics`: engine bodies, colliders and callbacks.
- `platformer`: jump arcs, coyote time and jump buffering on top of this tuning.
- `camera-systems`: following an interpolated body without jitter.
- `performance-optimization`: when the physics step itself is too slow.

## Version notes

Last verified: 2026-11-11.

- Godot 4.7: `physics/common/physics_interpolation` (default false),
  `max_physics_steps_per_frame` (default 8), `physics_ticks_per_second` (default 60); damping is
  `velocity *= max(1 - damp * step, 0)` in both `modules/jolt_physics/objects/jolt_body_3d.cpp`
  and `modules/godot_physics_3d/godot_body_3d.cpp` at the 4.7-stable tag.
- The tunnel test, the CCD mode results and the rate probe were run on Godot 4.7.2 headless.
- Unity 6.3: interpolation takes control of the transform and needs `Physics.SyncTransforms`
  after a direct write
  (https://docs.unity.com/en-us/engine/6000.3/script-reference/unityengine/rigidbody/interpolation).
