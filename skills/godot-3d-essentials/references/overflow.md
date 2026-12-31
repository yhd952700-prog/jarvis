- `AreaLight3D` and the dedicated MeshLibrary editor are new in 4.7.
- The AgX tonemapper exists since 4.4.
- No-environment ambient: Forward+/Mobile fall back to the default clear colour
  (`render_scene_data_rd.cpp`); Compatibility has no fallback (`rasterizer_scene_gles3.cpp`).
- Sources: [Godot releases](https://github.com/godotengine/godot/releases),
  [Godot 4.7 release page](https://godotengine.org/releases/4.7),
  [Environment and post-processing](https://docs.godotengine.org/en/stable/tutorials/3d/environment_and_post_processing.html),
  [render_scene_data_rd.cpp @ 4.8-stable](https://github.com/godotengine/godot/blob/4.8-stable/servers/rendering/renderer_rd/storage_rd/render_scene_data_rd.cpp),
  [rasterizer_scene_gles3.cpp @ 4.8-stable](https://github.com/godotengine/godot/blob/4.8-stable/drivers/gles3/rasterizer_scene_gles3.cpp).
