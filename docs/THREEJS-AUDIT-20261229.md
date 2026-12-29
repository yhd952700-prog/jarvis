# Three.js audit (queue 110, 2026-12-29)

Object: mrdoob/three.js, ~12.3万星 (queue snapshot), latest
r188 = npm 0.188.0 (2026-12-21). Licence MIT (LICENSE:
Copyright 2010-2026 three.js authors; verified via public
sources), direct use allowed with attribution kept. This
batch learned design only, copied no code, installed nothing.
Jarvis already uses three as sole 3D engine (boot particles,
Space office, mascots); this audit pins how it may be used.
Trade is one job Jarvis does, not singled out as core.

## Three piles

Already stronger in Jarvis: approval gate / outbound always
asks, Space isolation, no default model, spend caps,
telemetry default off, locked console shape, mascot family
as-is, low-spec degradation rule (fps/particles/shadows
only, Hughes ruling).

Missing and worth learning (landed): 3D scene admission
judgement `render_value.judged_three_scene/
three_scene_may_render`, sole authority. Exact revision
pinned `0.188.0` — three stays 0.x where each minor may
break APIs, so caret/`latest` ranges refuse by name
(`refuse_unpinned_revision`); one engine only, a second
3D engine refuses (`refuse_second_engine`); renderer named
webgl2/webgpu; dispose-on-unmount mandatory because GPU
resources are manual in three (`refuse_no_disposal`);
pixel ratio bounded (0, 2]; degradation may cut only
fps/particles/shadows, never mascots or scene content
(`refuse_degrade_scope`); garbage reads None, never renders.

Not learning: a second 3D engine beside three (Babylon/
Godot/PlayCanvas are queue 111-113, judged against this
sole-engine rule), WebXR/VR surfaces (no Hughes need),
Gaussian-splat defaults changing scene look silently,
examples/ code as product surface, floating `latest`
upgrades without regression.

Registered triggers (await real 3D wiring): revision
upgrade judgement (migration guide read + dual-end
screenshot regression before pin moves), WebGPU fallback
judgement (webgpu unavailable -> named webgl2 fallback,
never silent blank), asset loader admission (glTF/texture
source + size bounds), context-loss recovery judgement.

## Verification

Guard `tests/test_threejs_scene_guard.py` red first
(ImportError) then green 5; narrow regression threejs +
a2ui + render-check guards 14 passed (`--noconftest`
labelled, terminal state is CI's); ruff F,E9 clean.
Unverified: CI terminal, full conftest, real three scene
wiring in workbench, GPU/WebGL on Hughes machine, Windows
real machine, Hughes visual check.
