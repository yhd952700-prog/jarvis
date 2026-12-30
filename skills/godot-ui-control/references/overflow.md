- **Mixing manual position with Containers.** A container child cannot keep its own
  position or anchors; the container overwrites them on every sort. To nudge, rotate or
  scale one (a hover pop), set `offset_transform_enabled = true` and use
  `offset_transform_position`/`_rotation`/`_scale`, which the container leaves alone.
- **Anchors vs offsets.** Anchors are fractions of the parent; offsets are pixels from the
  anchored point. Positioning with anchors at 0 makes UI ignore window size.
- **UI under a `Node2D`** doesn't theme, anchor or take focus correctly. Keep UI in a
  `Control` subtree, under a `CanvasLayer` for HUDs.
- **Gamepad does nothing** → nothing has focus. Call `grab_focus()` when the screen opens;
  plain `Control`s default to `FOCUS_NONE`, `FOCUS_CLICK` is mouse-only, and
  `grab_focus()` on a `FOCUS_NONE` control only prints a warning.
- **Invisible full-rect panel swallows clicks** → its `mouse_filter` is `STOP`. Set
  `MOUSE_FILTER_IGNORE` on decorative panels and HUD roots.
- **Looks right in the editor, cramped or off-screen on ultrawide or 4:3** → stretch
  `aspect` is `keep` (black bars) or the panel is anchored to a corner instead of the
  edge it should follow. Test the sizes the UI actually gets (Pattern 4).
- **Theme vs override.** Per-node `add_theme_*_override` calls beat the inherited `Theme`;
  many of them defeat central theming and make restyling slow.
- **`rect_*` properties are renamed.** Godot 3's `rect_size`/`rect_position`/`rect_min_size`
  are now `size`/`position`/`custom_minimum_size`.

## References

- Read `references/layout-and-theming.md` when you need the anchor/offset maths, every
  Container type, size-flag values, building a Theme and StyleBox in code, focus neighbour
  wiring, offset transforms, the built-in `VirtualJoystick`, or common Control signals.

## Related skills

- `game-ui-ux` for engine-neutral rules: scaling, safe areas, focus flow, screen stack.
- `godot-animation` for Tween-based UI transitions.
- `godot-signals-groups` for wiring UI events to game logic.
- `input-systems` for rebindable input and multi-device focus.
- `card-game` / `visual-novel` for UI-heavy genre templates.

## Version notes

[Godot 4.8 migration](https://docs.godotengine.org/en/4.8/tutorials/migrating/upgrading_to_godot_4.8.html)

New projects default to Balloon focus navigation. Check `gui/common/auto_focus_strategy`
before comparing an upgraded menu with a new one. Test keyboard and gamepad paths.
Alt+Enter now maps to `ui_toggle_fullscreen`. Remove duplicate fullscreen handlers or
disable `display/window/size/enable_toggle_fullscreen_shortcut` if you need your own.

Last verified: 2026-12-16 against Godot 4.8-stable: the notes below match the 4.8 class
reference, `main.cpp` and `--help`, and its GDScript snippets were compile-checked on a 4.8 headless binary,
with errors only for names your project supplies (API cheat sheets were checked name by name against the
4.8 class reference).

- `Control.offset_transform_*` and the `VirtualJoystick` node are new in 4.7.
- Default base size is 1152x648 and default stretch mode is `disabled`, aspect `keep`.
- `--write-movie` with a `.png` path writes an image sequence (`menu00000000.png`, ...). The
  frame size is the base size, replaced by Window Width/Height Override unless stretch mode
  is `viewport`. `--resolution` only sizes the window, and Movie Maker crops and scales a
  window of another shape to the frame size (`main.cpp`, `movie_writer.cpp`). On 4.8,
  `--resolution 2560x1080` gave 1152x648 frames with the right edge cropped off, and an
  `override.cfg` with the overrides gave 2560x1080 frames.

Sources: [Control @ 4.8-stable](https://github.com/godotengine/godot/blob/4.8-stable/doc/classes/Control.xml),
[ProjectSettings @ 4.8-stable](https://github.com/godotengine/godot/blob/4.8-stable/doc/classes/ProjectSettings.xml),
[main.cpp @ 4.8-stable](https://github.com/godotengine/godot/blob/4.8-stable/main/main.cpp),
[movie_writer.cpp @ 4.8-stable](https://github.com/godotengine/godot/blob/4.8-stable/servers/movie_writer/movie_writer.cpp),
[Multiple resolutions](https://docs.godotengine.org/en/stable/tutorials/rendering/multiple_resolutions.html),
[Godot 4.7 release](https://godotengine.org/releases/4.7).
