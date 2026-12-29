# Godot audit (queue 112, 2026-12-29)

Object: godotengine/godot, about 122k stars (queue snapshot),
multi-platform 2D/3D game engine. Licence MIT (Copyright
2014-present Godot Engine contributors; 2007-2014 Juan
Linietsky, Ariel Manzur; public sources verified, licence
text inclusion is the condition; third-party libraries and
logo under their own licences, not taken). Design learned
only, no code copied, not installed/run/cloned, no real
accounts touched. Trade is only one job Jarvis does, not a
core.

## Three piles

- Already stronger: approval gate / outbound always asks,
  Space isolation, no default model, spend caps, telemetry
  off by default, shape locked, mascot family as-is,
  three.js sole 3D engine with pinned revision (queue 110).
- Missing and worth learning (landed): scene-instance
  discipline. Godot composes reusable scene subtrees wired
  by typed signals; autoload singletons are global-state
  debt; resources are shared by reference unless
  duplicated, so mutating a shared resource corrupts every
  instance; nodes are freed deferred (queue_free) so
  in-flight signals never touch dead nodes. Landed as sole
  authority `render_value.judged_scene_instance /
  scene_instance_may_mount`: registered catalog only, typed
  signal args (str/int/float/bool, untyped refused), at
  most 3 named unique singletons, shared-resource mutation
  refused, node count 1-5000, deferred free mandatory,
  garbage reads None and never mounts.
- Not learning: whole Godot engine/editor as second 3D
  authority beside three.js, GDScript/C# runtime, export
  templates as packaging authority, Asset Library addons
  unpinned, logo/brand assets.
- Registered triggers: scene catalog registry generation,
  signal schema versioning, resource duplication proof,
  export-preset pinning if a native shell is ever chosen;
  await real 3D wiring.

## Verification

Guard red first (ImportError), then green 5; narrow
regression godot+threejs 10 passed (`--noconftest`
labelled, terminal state is CI); ruff F,E9 clean. Blind
draw: node_count 5000 mounts, 5001 refused, empty
singleton name and dict signal arg refused.

Unverified: CI terminal, full conftest, real scene
wiring, GPU/WebGL, Windows real machine, upstream
runtime, Hughes visual check.

## Seven hats / self-mockery / promise

Owner's eyes: no installable package changed. Opponent
author: Godot ships games on every platform today.
Evidence judge: judgement only, not a scene. Maintainer
in a year: catalog/signals bounds are explicit constants.
Red team: unregistered scene and untyped signal refused.
Paying customer: would not pay for a judgement. Wild dog:
no download. Promise: real backend estimate 2026-12-31
to 2027-01-02 stays on the wall, this batch does not
repay it.
