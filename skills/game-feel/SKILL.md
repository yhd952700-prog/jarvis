---
name: game-feel
description: "Adds engine-neutral juice to a working mechanic: trauma-based screen shake, hit-stop, eased tweens, squash and stretch, and knockback. Use when the game feels flat, weightless or not punchy, or hits and jumps should feel satisfying. Not for coyote time (`platformer`), input buffering (`input-systems`), camera follow (`camera-systems`) or HUD layout (`game-ui-ux`)."
version: 1.0.0
author: gamedev-skills contributors
license: Apache-2.0
source_tier: third_party
category: creation
capabilities: []
allowed-tools: []
metadata:
  upstream_repo: "gamedev-skills/awesome-gamedev-agent-skills"
  upstream_commit: 2edd54a2af7234030770e862b155057df79988be
  upstream_path: skills/disciplines/game-feel/SKILL.md
  extraction: 'SKILL.md + references/*.md only; scripts/agents/assets/host references stripped; see skills/NOTICE.md'
---

> **Jarvis gate:** Local game drafts only; workbench shape/mascot locked, publish/spend Hughes-approved, verify by playing not by assertion.


# Game feel (juice)

Make a working action feel as good as it plays. A footfall sound, a moment of stillness
or a small puff of dust can tell the player exactly when they landed. Keep visual changes
off collision bodies. Hit-stop changes simulation time, so test input and timers too.

## When to use

- A hit, jump, landing, dash, pickup, death or button press works but feels weak.
- Adding or tuning shake, hit-stop, easing, squash and stretch, flash, knockback, number pops.
- Deciding how much juice is enough, and adding reduce-shake and reduce-flash options.

**Not this skill:** jump controller math (`platformer`), generic input buffering and rebinding
(`input-systems`), camera follow, deadzones and look-ahead (`camera-systems`, which exposes the
offset this skill writes), mixing and ducking (`audio-design`), shader dissolves
(`shader-programming`), tween and particle node APIs (`godot-animation`, `unity-animation`).

## Workflow

1. **Find the event.** Try the interaction with effects off. Does the input register
   on time? Can the player tell whether it worked? Hook a real state change such as `hit`,
   `landed` or `picked_up`. If the mechanic emits none, add a signal or C# event first
   instead of polling. If prediction or rollback replays it, suppress duplicate cues.
2. **Give each event a tier** (table below) and fire that tier's bundle from one
   `feedback(tier, pos)` call, so the whole game stays proportional. Start with 2-3
   channels and add one at a time until the event reads. A tiny change in pose can do more
   for a jump than a camera shake. Save hit-stop and strong shake for the medium and large tiers.
3. **Ease everything that moves.** Overshoot (`back`) for pops, ease-out for settling,
   ease-in only for anticipation. Keep direct control responsive. During a freeze, shake
   decay and UI tweens run on real time. The frozen pose does not.
4. **Ship accessibility toggles**: shake strength 0-100 %, reduce flashing and reduce camera
   motion ([recipes](references/feedback-recipes.md)). With all three reduced, and with
   sound muted, the outcome must still read.
5. **Verify headless, then by eye.** Fire the event twice 30 ms apart. Assert that time
   scale is back to its pre-hit value (1.0 in normal play) once the longer stop ends,
   trauma reaches 0 within `1 / decay` real seconds even at time scale 0, and every scale
   tween ends at its rest value. Change scenes mid-effect and check the same values. Then
   ask the user to play and report whether the hit reads, whether anything feels nauseating
   and whether a late input during the freeze registers when play resumes.

## Tiers

| Tier | Trauma | Hit-stop | Particles | Extra | Example events |
|------|:------:|:--------:|:---------:|-------|----------------|
| small | 0.10-0.20 | none | 0-4 | tick SFX | footstep, coin, UI hover |
| medium | 0.30-0.50 | 0.04-0.06 s | 6-12 | flash | normal hit, landing, pickup |
| large | 0.70-1.00 | 0.10-0.15 s | 20-40 | flash, zoom, number | crit, boss hit, death, explosion |

## Patterns

### 1. Screen shake from decaying trauma

Here the camera owns its local rotation and offset. Put follow and look-ahead on
a parent. Disable `ignore_rotation` on the camera to see roll, or leave it on if
the horizon should stay level.

```gdscript
# Godot 4.7–4.8. Measure elapsed time independently of slow motion.
extends Camera2D
@export_range(0.01, 10.0) var decay := 1.2
@export var max_offset := Vector2(12, 8)
@export var max_roll := 0.06
@export_range(0.0, 1.0) var strength := 0.7
var trauma := 0.0
var _t := 0.0
var _last := 0
var _rest: Vector2
var _angle: float

func _enter_tree() -> void:
    _rest = offset
    _angle = rotation

func add_trauma(amount: float) -> void:
    if trauma <= 0.0:
        _last = Time.get_ticks_usec()
    trauma = minf(trauma + maxf(0.0, amount), 1.0)

func _process(_delta: float) -> void:
    if trauma <= 0.0:
        return
    var now := Time.get_ticks_usec()
    var dt := (now - _last) / 1_000_000.0
    _last = now
    trauma = maxf(trauma - decay * dt, 0.0)
    var shake := trauma * trauma * strength
    _t += dt * 30.0
    offset = _rest + max_offset * Vector2(sin(_t * 1.7), sin(_t * 2.3)) * shake
    rotation = _angle + max_roll * shake * sin(_t * 1.1)

func _exit_tree() -> void:
    trauma = 0.0
    offset = _rest
    rotation = _angle
```

Unity: drive `CinemachineBasicMultiChannelPerlin` `AmplitudeGain`/`FrequencyGain` from
`trauma * trauma`, decaying with `Time.unscaledDeltaTime`; for one-off hits use a
`CinemachineImpulseSource` on the hitter and a `CinemachineImpulseListener` on the camera.

### 2. Hit-stop that survives overlapping hits

Use **one owner** for game speed. If a pause menu or slow-motion system already manages
it, add the effect there. These standalone examples keep the slowest speed until the last
deadline and restore the previous speed on exit. A hit during slow motion should never
speed up the game. For multiplayer, consider local visual feedback instead of slowing
the whole simulation.

```gdscript
# Godot 4.7–4.8. Attach once, not to every actor.
extends Node
var _until := 0
var _previous := 1.0

func hit_stop(duration := 0.08, slow := 0.05) -> void:
    if duration <= 0.0 or not is_inside_tree():
        return
    if _until == 0:
        _previous = Engine.time_scale
    _until = maxi(_until, Time.get_ticks_usec() + ceili(duration * 1_000_000))
    Engine.time_scale = minf(Engine.time_scale, maxf(slow, 0.0))

func _process(_delta: float) -> void:
    if _until > 0 and Time.get_ticks_usec() >= _until:
        _restore()

func _restore() -> void:
    if _until > 0:
        Engine.time_scale = _previous
        _until = 0

func _exit_tree() -> void:
    _restore()
```

```csharp
// Unity 6.3. Members of one active MonoBehaviour.
double until;
float previous;

public void HitStop(float duration = 0.08f, float slow = 0.05f) {
    if (!isActiveAndEnabled || duration <= 0f) return;
    if (until == 0) previous = Time.timeScale;
    until = System.Math.Max(until, Time.realtimeSinceStartupAsDouble + duration);
    Time.timeScale = Mathf.Min(Time.timeScale, Mathf.Max(0f, slow));
}

void Update() {
    if (until > 0 && Time.realtimeSinceStartupAsDouble >= until) Restore();
}

void Restore() {
    if (until == 0) return;
    Time.timeScale = previous;
    until = 0;
}

void OnDisable() => Restore();
```

### 3. Squash, stretch and overshoot

```gdscript
# Godot 4.7–4.8. Use on a visual child so collision stays unchanged.
extends Node2D
var _pop: Tween
var _base: Vector2

func pop() -> void:
    if _pop and _pop.is_valid():
        _pop.kill()
    else:
        _base = scale
    scale = _base * Vector2(1.25, 0.8)
    _pop = create_tween()
    _pop.tween_property(self, "scale", _base, 0.18).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)

func _exit_tree() -> void:

Continued in references/overflow.md.
