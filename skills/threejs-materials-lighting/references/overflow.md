 conversion
  run only when rendering straight to the canvas. End the `EffectComposer` chain with
  `OutputPass`.
- **Environment light too strong or weak** → scale it with `scene.environmentIntensity`;
  `material.envMapIntensity` only affects a material's own `envMap`.
- **`PCFSoftShadowMap` logs a warning** → since r182 `PCFShadowMap` is already soft and
  `PCFSoftShadowMap` falls back to it.
- **Point-light shadows tank the frame rate** → each renders the scene six times. Keep one
  shadow-casting directional light and fake the rest.

## References

- Read [`references/materials-lights-table.md`](references/materials-lights-table.md) when
  choosing among materials, looking up light parameters and units, fixing transparency
  sorting or `alphaTest` cutouts, building IBL from `RoomEnvironment` without an HDR file, or
  choosing a tone mapping curve with post-processing.

## Related skills

- `game-visuals` can help identify which highlight, reflection or shadow the player wants.
- `threejs-scene-setup`: renderer, camera and loop.
- For a black imported model, use `threejs-gltf-loading` to inspect the mesh materials in
  `gltf.scene`. Try a known light and environment before replacing the original textures.
- `shader-programming`: custom shader effects as a technique.

## Version notes

Last verified: 2026-12-27 against three r188 (npm `three@0.188.0`, published 2026-12-21). The
patterns ran on r187 and r188 side by side in headless Chromium.

- r155 made physically based lighting the default; r163 added `scene.environmentIntensity`;
  r180 deprecated `RGBELoader` in favour of `HDRLoader`; r182 made `PCFShadowMap` soft; r183 repositioned
  `RoomEnvironment`; r187 rebuilt PMREMs on cube render targets and removed
  `CubeUVReflectionMapping`, so IBL looks slightly different after an upgrade.
- r188 made ambient and hemisphere lights reflect
  ([#35580](https://github.com/mrdoob/three.js/pull/35580)), softened ambient occlusion
  ([#35586](https://github.com/mrdoob/three.js/pull/35586)) and stopped `LightProbe` from
  lighting anything (use `scene.environment`). Lambert and Phong materials, directional light
  and shadows render as in r187.
- Shadow `mapSize` still defaults to 512 in r188.
- Sources: [r188 release notes](https://github.com/mrdoob/three.js/releases/tag/r188),
  [Migration Guide 187→188](https://github.com/mrdoob/three.js/wiki/Migration-Guide#187--188),
  [r188 source](https://github.com/mrdoob/three.js/tree/r188/src).
