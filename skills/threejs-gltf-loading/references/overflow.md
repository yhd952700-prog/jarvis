instance steps merged them. Re-run with `--flatten false --join-named false --instance false`.
- **Baked offsets fight runtime control** → exporters can bake scale or rotation into child
  nodes. Dump names and local transforms first; re-parent a part under a fresh `Object3D`
  for a clean pivot, or ask for a re-export with applied transforms.

## References

- Read [`references/loaders-and-animation.md`](references/loaders-and-animation.md) for a
  `LoadingManager` progress bar across many loaders, spawning many animated enemies with
  `SkeletonUtils.clone`, `AnimationAction` looping and blending detail, decoder hosting
  notes, and exporter checklists to hand to an artist.

## Related skills

- `threejs-scene-setup`: renderer, camera and loop.
- `threejs-materials-lighting`: lighting and environment so PBR models look right.
- `create-game-assets`: briefing, sourcing and checking the 3D assets themselves.
- `fps-shooter`: a 3D genre that builds on these skills.

## Version notes

Last verified: 2026-12-27 against three r188 (npm `three@0.188.0`, published 2026-12-21).
`@gltf-transform/cli` 4.5.1 was checked 2026-11-30 and is still the latest release.

- r185: `DRACOLoader` and `KTX2Loader` default to their bundled decoder folders;
  `DRACO_GLTF_CONFIG` added; `DRACOLoader.setDecoderConfig()` deprecated (removal planned
  for r194). r183: `KHR_meshopt_compression` supported next to `EXT_meshopt_compression`.
  r181: `KTX2Loader.detectSupportAsync()` deprecated.
- r188 ships the same DRACO and Basis decoder files as r187 and needs no change here. The
  patterns loaded DRACO, KTX2 with Meshopt, and an animated, cloned character on both.
- gltf-transform 4.5.1 `optimize` defaults: `--compress meshopt`, `--flatten true`,
  `--join true`, `--join-named true`, `--instance true` (`--instance-min 5`),
  `--simplify true`, `--texture-compress auto`, `--texture-size 2048`.
  `--texture-compress ktx2` needs the `ktx` command from KTX-Software 4.4.0 or newer on
  `PATH`.
- Sources: [r188 release notes](https://github.com/mrdoob/three.js/releases/tag/r188),
  [r188 DRACOLoader.js](https://github.com/mrdoob/three.js/blob/r188/examples/jsm/loaders/DRACOLoader.js),
  [r188 GLTFLoader.js](https://github.com/mrdoob/three.js/blob/r188/examples/jsm/loaders/GLTFLoader.js),
  [glTF Transform CLI](https://gltf-transform.dev/cli), `npx @gltf-transform/cli optimize --help`.
