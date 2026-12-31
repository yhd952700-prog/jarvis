- `godot-gdscript` for language, lifecycle and `@onready`.
- `godot-signals-groups` to decouple instanced scenes from their spawner.
- `godot-resources` to share data between instances without duplicating it.
- `godot-gdscript-headless-testing` to turn the smoke run into a CI test.
- `save-systems` to persist scene/game state across runs.

## Version notes

Last verified: 2026-12-16 on Godot 4.8-stable, the current stable release: the instancing
example passes the repo's headless test, its GDScript snippets were compile-checked on a 4.8 headless binary,
with errors only for names your project supplies, and the notes below match the 4.8 class
reference and CLI.

- `SceneTree.scene_changed` exists since 4.5; `change_scene_to_node()` since 4.6.
- `.uid` sidecar files for scripts and shaders since 4.4.
- `--scene`, `--fixed-fps`, `--quit-after` and `--import` are listed in the 4.8 CLI.

Sources: [Godot releases](https://github.com/godotengine/godot/releases),
[main.cpp @ 4.8-stable](https://github.com/godotengine/godot/blob/4.8-stable/main/main.cpp),
[SceneTree class reference @ 4.8-stable](https://github.com/godotengine/godot/blob/4.8-stable/doc/classes/SceneTree.xml),
[Singletons (Autoload)](https://docs.godotengine.org/en/stable/tutorials/scripting/singletons_autoload.html).
