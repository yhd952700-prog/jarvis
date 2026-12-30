- `godot-gdscript-headless-testing`: tests before the export step in CI.
- `godot-multiplayer`: the dedicated-server code you export.
- `godot-csharp`: .NET export limits.
- `steam-publish` / `itch-publish`: getting the build to players.

## Version notes

[Godot 4.8 migration](https://docs.godotengine.org/en/4.8/tutorials/migrating/upgrading_to_godot_4.8.html)

Custom Android templates now use `res://android/build/dataLib/src/main/`
for `res/` and `java/com/godot/game/GodotApp.java`. Check custom copy tasks and reapply
local changes to a matching template.

Last verified: 2026-12-16 with the Godot 4.8-stable CLI: a headless pack export of a test
project ran with `--main-pack`; with no templates installed, a release export exited 1 with
"No export template found"; the flags used are in the 4.8 `--help`; and the GDScript snippets
were compile-checked on 4.8, with errors only for names your project supplies.

Pattern 4 was run on 2026-12-27 with 4.8-stable debug and release exports on Linux. A release
export that crashed left an empty `godot.log`; with `flush_stdout_on_print` it kept every line.
Windows and macOS use the same logger code (`core/io/logger.cpp`) but were not run.

- Web *Thread Support* is off by default since 4.3; web exports always use Compatibility.
- 4.7 adds per-platform template downloads. Confidential export options have lived in
  `.godot/export_credentials.cfg` since at least 4.2.
- Sources: [Godot releases](https://github.com/godotengine/godot/releases),
  [Exporting projects](https://docs.godotengine.org/en/stable/tutorials/export/exporting_projects.html),
  [Exporting for the Web](https://docs.godotengine.org/en/stable/tutorials/export/exporting_for_web.html),
  [Command line tutorial](https://docs.godotengine.org/en/stable/tutorials/editor/command_line_tutorial.html),
  [main.cpp @ 4.8-stable](https://github.com/godotengine/godot/blob/4.8-stable/main/main.cpp).
