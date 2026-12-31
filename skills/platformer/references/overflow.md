- **Godot 4:** run the controller in `_physics_process`; `Input.is_action_just_pressed()`
  reports presses per physics tick, so it is safe there. `is_on_floor()` is valid after
  `move_and_slide()`. Body API, slopes and moving platforms: `godot-2d-movement`.
- **Unity 6:** `Rigidbody2D.linearVelocity` (`velocity` is obsolete). Record the press in
  `Update` (set a flag or the tick number) and consume it in `FixedUpdate`; polling a "pressed
  this frame" call inside `FixedUpdate` can miss or repeat presses. y points up, so flip the
  signs above. One-way platforms: `PlatformEffector2D`.
- **Phaser 4 Arcade:** `body.blocked.down` or `body.onFloor()`, `Phaser.Input.Keyboard.JustDown`
  in `update`; y points down. See `phaser-arcade-physics`.

## Gotchas

- **Jump height changes with frame rate** → integration runs on a variable `dt`. The usual
  "add gravity, then move" step peaks short by about `v0 * dt / 2` (about 5% of a 3.5-tile jump
  at 60 Hz, more at 30 Hz). Run on the fixed tick and design to the simulated apex, or use the
  half-step update (refs §1, `--integrator half`).
- **Double jump inside the coyote window** → coyote was not zeroed when the jump fired, or it
  refreshes while still rising off the floor on the first tick. Consume both timers on jump and
  refresh coyote only when `velocity.y >= 0`.
- **Buffered jump is always full height** → the release happened before landing, so the
  release edge never reaches the rising jump. Check the held state when the buffered jump fires.
- **Head-bonk keeps the jump sustained** → a ceiling hit must zero upward speed and end the
  variable-height hold (Celeste allows 0.05 s of grace before ending it).
- **Player is flung off or doubles speed leaving a moving platform** → platform velocity added
  twice. Godot's `CharacterBody2D` already adds it on leave (`platform_on_leave`); Unity's
  `CharacterController` does not carry riders at all (refs §6).
- **Wall jump eats the ground jump or the double jump** → resolve one buffered press in
  ground/coyote, then wall, then air order, with an explicit air-jump refresh rule (refs §9).
- **Snagging on tile seams** → per-tile box colliders. Merge level collision into larger shapes
  and use one capsule or rounded box for the player.
- **Falling through thin floors** → terminal speed moves more than half a tile per tick. The
  calculator warns; cap fall speed or enable continuous collision (`physics-tuning`).
- **Presses lost in Unity** → input polled in `FixedUpdate`. Latch it in `Update`.

## References

- `references/feel-tuning.md`: read when you need the jump math derivation and half-step
  integrator, apex hang and fast-fall code, ceiling corner correction, one-way drop-through,
  moving-platform behaviour per engine, or the full wall slide and wall jump resolver.
- `scripts/jump_tuner.py --help`: every option of the calculator and the log check.

Related: `level-design` (teaching order, pacing), `camera-systems` (platformer camera
deadzone and look-ahead), `game-feel` (landing dust, squash, hit-stop), `input-systems`
(rebinding, gamepad, generic input buffers).

## Version notes

Last verified: 2026-11-30.

- Celeste numbers: `Source/Player/Player.cs` in https://github.com/NoelFB/Celeste (MIT, file
  released 2018): `JumpGraceTime` 0.1, `JumpSpeed` -105, `VarJumpTime` 0.2, `Gravity` 900,
  `HalfGravThreshold` 40, `MaxFall` 160, `FastMaxFall` 240, `MaxRun` 90, `RunAccel` 1000,
  `AirMult` 0.65, `UpwardCornerCorrection` 4, `WallJumpForceTime` 0.16,
  `CeilingVarJumpGrace` 0.05. Height, apex time and tap hop were computed from these at 60 Hz.
- Godot 4.7.2: `Input.is_action_just_pressed` documents per-physics-tick behaviour
  (doc/classes/Input.xml).
- Unity 6.3 LTS: `Rigidbody2D.linearVelocity`; default fixed timestep 0.02 s
  (https://docs.unity.com/en-us/engine/6000.3/manual/physics-section/physics-overview/physics-optimization/cpu/frequency).
- Phaser 4.3.0 (checked 2026-12-14): Arcade `fixedStep` defaults to true; `Keyboard.JustDown` and `body.onFloor()`
  exist in the shipped typings.
- Jump-from-height-and-time method: Kyle Pittman, "Math for Game Programmers: Building a Better
  Jump", GDC 2016.
