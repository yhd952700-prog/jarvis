- `references/effects.md`: read when you need the GLSL-to-HLSL mapping table, clip-space and
  matrix-order notes for porting, the full 2D outline, vignette and colour-grading shaders,
  per-engine notes (Godot, Unity URP, Unreal, three.js, PixiJS), or the performance checklist.

## Related skills

- `game-visuals` can help translate a desired look into an effect and compare it in motion.
- `godot-shaders`: Godot shading language, built-ins, render modes and a compile check.
- `threejs-materials-lighting`, `pixijs-rendering`: web material and filter wiring.
- `procedural-gen`: the noise that drives dissolve and procedural textures.
- `performance-optimization`: measuring what an effect costs per frame.

## Version notes

Last verified: 2026-11-30.

- All seven GLSL blocks in this skill and its reference compile with glslangValidator 16.6.0
  under `#version 330`, and under `#version 300 es` once uniform initializers are removed; with
  initializers the ES compile fails with "cannot initialize this type of qualifier"
  (https://github.com/KhronosGroup/glslang/releases/tag/16.6.0).
- three.js r188 (npm 0.188.0, checked 2026-12-27): `WebGPURenderer` runs node materials only.
- PixiJS 8.23.0: `Filter.from` passes `gl` to `GlProgram.from`, whose options type requires
  `vertex` and `fragment`; `defaultFilterVert` is exported from `src/filters/index.ts`
  (https://github.com/pixijs/pixijs/tree/v8.23.0/src/filters).
- WebGPU in browsers (gpuweb implementation status): Chrome and Edge 113+ on Windows x64, macOS
  and ChromeOS; Chrome 121+ on Android 12+ (ARM, Qualcomm, Intel) and 139+ for Imagination on
  Android 16+; Chrome on Linux 144+ for Intel Gen12+ and 147+ for NVIDIA on Wayland, others
  behind a flag; Safari 26 on macOS, iOS, iPadOS and visionOS; Firefox 141+ on Windows, 145+ on
  macOS 26 and 147+ on all Apple Silicon macOS; Firefox on Linux and Android not yet in stable
  (https://github.com/gpuweb/gpuweb/wiki/Implementation-Status). Keep a WebGL 2 path for a web
  game.
