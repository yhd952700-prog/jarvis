---
name: godot-export
description: "Exports Godot 4 projects: templates, export_presets.cfg for desktop, Web and Android, command-line exports and web COOP/COEP headers. Use on \"No export template found\", a blank web build, a SharedArrayBuffer error, files missing after export, or an exported game that closes or breaks for players wit"
version: 1.0.0
author: gamedev-skills contributors
license: Apache-2.0
source_tier: third_party
category: creation
capabilities: []
allowed-tools: []
metadata:
  upstream_repo: "gamedev-skills/awesome-gamedev-agent-skills"
  upstream_commit: 87a50afff22be42be0deb8f60c85fac1189794e4
  upstream_path: skills/godot/godot-export/SKILL.md
  extraction: 'SKILL.md + references/*.md only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

> **Jarvis gate:** Local game draft only; Jarvis workbench定版 and mascot locked, publish/spend Hughes-approved, verify by real playtest.

# Godot Export & Builds (4.x)

Turn a project into builds from export presets on the command line, then prove the build
runs. Targets **Godot 4.8**; export templates must match the editor version exactly, so
read `config/features` in `project.godot` and the CI's Godot version first.

## Workflow

1. **Read `export_presets.cfg`.** Each `[preset.N]` has a `name` (what the CLI wants), a
   `platform` and an `export_path`. Use *Project > Export* in a connected editor for missing
   presets or a known matching template. Verify paths. Never copy signing secrets.
2. **Install matching templates** (*Editor > Manage Export Templates*, or unpack the
   `.tpz` so its files land in the folder the error message names, for example
   `~/.local/share/godot/export_templates/4.8.stable/` on Linux). `--export-pack` needs
   none.
3. **Export from the CLI**, from the project folder, into a folder that already exists:
   `godot --headless --export-release "<preset name>" build/<platform>/<file>`.
4. **Per platform:** Web needs COOP/COEP headers only when the preset's *Thread Support* is
   on (off by default); Android needs SDK paths and a keystore; macOS needs signing and
   notarization to pass Gatekeeper.
5. **Verify before you finish:**
   - The export command exits 0 and the output file exists. A non-zero exit always means
     failure (missing template, unknown preset, unwritable path); the reason is in the log.
   - Smoke-run the exported data without templates: `godot --headless --path <project> --export-pack "<preset>" build/game.pck`,
     then `godot --headless --main-pack build/game.pck --quit-after 300 > run.log 2>&1` and
     `grep -nE "SCRIPT ERROR|^ERROR:" run.log`. This catches files the preset's filters left
     out and `res://` writes, because it loads only what was packed.
   - For a Linux or server build, run the binary itself the same way:
     `./build/linux/game.x86_64 --headless --quit-after 300`. Use a debug export for the
     `SCRIPT ERROR` check: a release binary never prints one.
   - Where possible, launch on the target device. Create a test save, exit and reload
     it in the packaged build. Identify any untested platform, signing or device steps.

## Patterns

### 1. Command-line exports

```bash
mkdir -p build/windows build/linux build/web          # Godot will not create the folder
godot --headless --export-release "Windows Desktop" build/windows/game.exe
godot --headless --export-release "Linux"           build/linux/game.x86_64
godot --headless --export-release "Web"             build/web/index.html
godot --headless --export-debug   "Windows Desktop" build/windows/game_debug.exe
godot --headless --export-pack    "Linux"           build/game.pck   # .zip for a ZIP pack
godot --headless --export-patch   "Linux"           build/patch1.pck --patches build/game.pck
```

### 2. Detect the build at runtime

```gdscript
func _ready() -> void:
    if OS.has_feature("dedicated_server") or DisplayServer.get_name() == "headless":
        start_server_only()           # skip rendering and UI
    if OS.has_feature("web"):
        apply_web_settings()
    if OS.has_feature("demo"):        # a custom tag set in one preset's Features
        limit_content()
```

### 3. Write paths that survive export

```gdscript
const SAVE_PATH := "user://savegame.json"   # res:// is read-only inside a .pck

func _ready() -> void:
    print(OS.get_user_data_dir())           # where user:// lives on this platform
```

### 4. Know what went wrong for players

A release export hides script errors that the editor and debug exports log:

| In GDScript | Editor, debug export | Release export |
| --- | --- | --- |
| Engine method on a typed variable that is `null` or freed (`sprite.hide()`) | Logged, the function stops | **The game closes**, nothing logged |
| Property or script method on `null`, method on an untyped `null`, bad index, missing key | Logged, the function stops | Gives `null`, nothing logged, the next line runs |
| `assert()` | Logged, the function stops | Removed |
| `push_error()`, engine errors | Logged | Logged |

A crash also takes the end of the log with it, because a release build writes `print()` output in
blocks. Before you ship, set these under `[application]` in `project.godot`:

```ini
config/version="1.0.0"
run/flush_stdout_on_print=true
```

Then print the version in an autoload's `_ready()` and one line per important event (level
loaded, item picked up, save written). Every line now goes to disk at once, so don't print every
frame. Ask players for the whole `user://logs` folder: the next start renames the crashed
session's `godot.log`. For testers, send an `--export-debug` build, which logs every script error.

## Gotchas

- **`No export template found at the expected path`** → templates are missing or for another
  version (including beta/rc). Install the exact version; 4.7 can download one platform's
  templates instead of the full set.
- **`Invalid export preset name: ...`** → names are case- and space-sensitive; the output
  then lists the presets it found. Quote the name.
- **`Can't open file for writing`** → the output folder does not exist. `mkdir -p` first.
- **A file is missing only in the build** → files Godot does not import (`.txt` and other
  unrecognised extensions) are not exported unless listed in the preset's *Filters to export
  non-resource files* (`include_filter="*.txt"`). `.json` is a resource and exports by
  default. A `.csv` is imported as a translation, so the raw file is not in the build; to
  read it with `FileAccess`, set its import to *Keep File (exported as is)* in the Import
  dock. Resources excluded by `exclude_filter` vanish too.
- **Saving works in the editor, fails in the build** → the game writes under `res://`. Use
  `user://`.
- **Web build: blank page or `SharedArrayBuffer` error** → *Thread Support* is on and the host
  does not send `Cross-Origin-Opener-Policy: same-origin` and
  `Cross-Origin-Embedder-Policy: require-corp`. Turn threads off, enable the host's option
  (itch.io has one), or use the PWA option that adds the headers. `file://` never works.
- **Web build looks different** → web always uses the Compatibility renderer.
- **C# project will not export to web** → not supported in Godot 4; see `godot-csharp`.
- **A player's game closes and `godot.log` shows no error** → a release export says nothing when
  it crashes: the crash handler and `NOTIFICATION_CRASH` are only in debug builds. An empty log,
  or one that stops in the middle of a line, usually means a crash, and it came after the last
  line you can read. Look for a `null` or freed object in the code that runs next (Pattern 4),
  and test the fix in a release export.
- **"No errors in the new release logs, so it's fixed"** → release exports never log script errors.
  Look for the bug's effect in the logs, or give testers a debug export.
- **Secrets end up in Git** → keystore passwords and encryption keys live in
  `.godot/export_credentials.cfg`, not `export_presets.cfg`. Keep `.godot/` ignored and
  supply secrets in CI through environment variables or a restored file.
- **Shipping a debug build** → `--export-debug` keeps the remote debugger and debug checks;
  ship `--export-release`.

## References

- Read `references/presets-and-cli.md` for the `export_presets.cfg` layout, every useful CLI
  flag, feature tags, web, Android and Apple setup, PCK patches and DLC, and why PCK
  encryption needs custom templates.

## Related skills

> Continued in references/overflow.md.
