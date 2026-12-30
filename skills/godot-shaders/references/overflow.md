- `shader-programming` for the effect technique (dissolve, outline, fresnel, vignette).
- `godot-3d-essentials` for materials, environment and where spatial shaders live.
- `godot-ui-control` for applying shaders to UI.
- `godot-gdscript-headless-testing` to run Pattern 4 in CI.

## Version notes

[Godot 4.8 migration](https://docs.godotengine.org/en/4.8/tutorials/migrating/upgrading_to_godot_4.8.html)

For compositor effects after the transparent pass, depth is only resolved
when `access_resolved_depth` is true. Verify the pass and flag before debugging the shader.

Last verified: 2026-12-16 on a Godot 4.8-stable headless binary: every shader in this skill
and its reference compiled with Pattern 4 (a deliberately broken control shader printed
`SHADER ERROR`), and the GDScript example compiles.

- The headless (dummy) renderer compiles shaders with the engine's shader compiler and
  prints `SHADER ERROR:` lines; a `Shader` resource compiles lazily on first use.
- The render modes and built-ins listed in the reference exist in 4.8's
  `shader_types.cpp` and `shader_language.cpp`.

Sources: [dummy material_storage.cpp @ 4.8-stable](https://github.com/godotengine/godot/blob/4.8-stable/servers/rendering/dummy/storage/material_storage.cpp),
[shader.cpp @ 4.8-stable](https://github.com/godotengine/godot/blob/4.8-stable/scene/resources/shader.cpp),
[shader_types.cpp @ 4.8-stable](https://github.com/godotengine/godot/blob/4.8-stable/servers/rendering/shader_types.cpp),
[Shading language](https://docs.godotengine.org/en/stable/tutorials/shaders/shader_reference/shading_language.html),
[Upgrading from Godot 3 to 4](https://docs.godotengine.org/en/stable/tutorials/migrating/upgrading_to_godot_4.html).
