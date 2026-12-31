ost');
    ext.loseContext();
    await lost;
    const restored = once('webglcontextrestored');
    // Leave the loss handler before asking the browser to restore.
    setTimeout(() => ext.restoreContext(), 0);
    await restored;
  });
  await checkFrame('smoke-restored.png');
  console.log(JSON.stringify({ errors }, null, 2));
  if (errors.length) process.exitCode = 1;
} catch (error) {
  console.error(errors); // include the original page error even on a wait timeout
  throw error;
} finally {
  await browser.close();
}
```

Inspect both screenshots. The second should still show the scene. An advancing frame
counter and nonzero draw calls do not prove that textures and effects survived.
This test expects continuous WebGL animation. For render-on-demand scenes, explicitly
request a frame after restoration. WebGPU needs a separate device-loss check.

## Gotchas

- **`Failed to resolve module specifier "three"`** → no import map or bundler. Map both
  `"three"` and `"three/addons/"`; the addons entry must end with `/`.
- **Black canvas, no errors** → the camera sits inside or behind the object, or a lit
  material has no light. Move the camera back and test with `MeshNormalMaterial`.
- **Stretched view after resize** → the renderer was resized but `camera.aspect` and
  `updateProjectionMatrix()` were not updated.
- **Slow or hot on HiDPI and phones** → a pixel ratio of 2 draws four times the pixels of 1,
  so a cap of 2 does nothing on a 2× screen. Start at 1.25 to 1.5 and offer a resolution
  setting; adaptive resolution is in the reference.
- **Simulation freezes after the tab returns** → in r186 to r188 a loop timestamp passed to
  `timer.update(time)` can precede the visibility reset and give a negative delta. Call
  `update()` with no argument and clamp as in Pattern 3.
- **`THREE.Clock: This module has been deprecated`** → since r183; use `THREE.Timer`.
- **Old tutorials use `<script src="three.min.js">` or `examples/js/...`** → `examples/js` was
  removed in r148 and `build/three.min.js` in r161. Use modules and an import map.
- **OrbitControls feel dead** → with `enableDamping` on, `controls.update()` must run every
  frame.
- **Canvas goes black after a GPU reset or many tabs** → the WebGL context was lost.
  `WebGLRenderer` handles `webglcontextlost` and rebuilds its own state on restore; code that
  keeps raw GL objects or skips the loop while lost does not recover. Test with
  the `WEBGL_lose_context` extension as in Verify.
- **`.render() called before the backend is initialized`** (WebGPURenderer) → `await
  renderer.init()` before a direct `render()`/`compute()`, or render only from
  `setAnimationLoop`, which initialises first.
- **`Material "ShaderMaterial" is not compatible`, or `onBeforeCompile` is ignored**
  (WebGPURenderer) → it renders node materials only. Port the effect to TSL or stay on
  `WebGLRenderer`.

## References

- Read [`references/scene-graph.md`](references/scene-graph.md) for coordinate conventions,
  parenting with `Group`, `OrthographicCamera` for 2.5D, disposing geometries, materials and
  textures between levels, stopping the loop, render-on-demand, and adaptive resolution.

## Related skills

- `web-game-playtest`: exercise controls and inspect screenshots of local builds.
- `threejs-materials-lighting`: lights, shadows, PBR and environment maps.
- `threejs-gltf-loading`: loading models and playing their animations.
- `camera-systems`: follow, orbit and first-person camera design.
- `fps-shooter`: a 3D genre that builds on these skills.

## Version notes

Last verified: 2026-12-27 against three r188 (npm `three@0.188.0`, published 2026-12-21;
`@types/three@0.188.0`). WebGPU ran on a software adapter and on its WebGL 2 fallback, not on a
real GPU.

- `Timer.update()` is unchanged from r186 to r188, so the negative-delta note holds.
- Packages checked with r188 on 2026-12-27: `@react-three/fiber` 9.8.2 with
  `@react-three/drei` 10.7.9 installs and a small scene renders. `postprocessing` 6.39.6, which
  `@react-three/postprocessing` 3.2.2 needs, requires three below 0.188, so npm refuses the
  install; keep those projects on r187 until it allows r188.
- r188 removed several addons (the list is in `threejs-materials-lighting`) and changed how
  ambient and hemisphere lights look.
- The r188 WebGPU examples still map `three` and `three/webgpu` to `build/three.webgpu.js`.
- Sources: [r188 release notes](https://github.com/mrdoob/three.js/releases/tag/r188),
  [Migration Guide](https://github.com/mrdoob/three.js/wiki/Migration-Guide),
  [r188 Timer.js](https://github.com/mrdoob/three.js/blob/r188/src/core/Timer.js),
  [r188 responsive rendering manual](https://github.com/mrdoob/three.js/blob/r188/manual/pages/responsive.html),
  [WebGLRenderer.js context handling](https://github.com/mrdoob/three.js/blob/r188/src/renderers/WebGLRenderer.js).
