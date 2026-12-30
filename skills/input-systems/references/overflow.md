Keyboard bindings use `physical_keycode` with `keycode` left at 0, which makes Godot match by key
position, so WASD stays in place on AZERTY or Dvorak. For the player's own label, pass the key
code from `DisplayServer.keyboard_get_label_from_physical(physical_keycode)` to
`OS.get_keycode_string()`. Reset to defaults with `InputMap.load_from_project_settings()`. Unity:
`PerformInteractiveRebinding()` and `SaveBindingOverridesAsJson()`/
`LoadBindingOverridesFromJson()`. Unreal: Enhanced Input User Settings with player-mappable keys.

### 5. Binding audit (headless, exits 1 on problems)

```gdscript
# tools/audit_bindings.gd: godot --headless --path . --script res://tools/audit_bindings.gd
extends SceneTree

const KEYBOARD_ONLY := [&"toggle_console"]   # actions allowed to have no gamepad binding

func _initialize() -> void:
    var problems := PackedStringArray()
    var actions := InputMap.get_actions().filter(func(a): return not String(a).begins_with("ui_"))
    for i in actions.size():
        var action: StringName = actions[i]
        var events := InputMap.action_get_events(action)
        if not events.any(func(e): return e is InputEventKey or e is InputEventMouseButton):
            problems.append("%s: no keyboard or mouse binding" % action)
        if action not in KEYBOARD_ONLY and not events.any(
                func(e): return e is InputEventJoypadButton or e is InputEventJoypadMotion):
            problems.append("%s: no gamepad binding" % action)
        for other in actions.slice(i + 1):
            for e in events:
                for o in InputMap.action_get_events(other):
                    if e.is_match(o, true):       # exact: axis direction and modifiers count
                        problems.append("%s and %s share %s" % [action, other, e.as_text()])
    for p in problems:
        printerr("BINDING: ", p)
    print("Checked %d actions, %d problems" % [actions.size(), problems.size()])
    quit(1 if problems.size() > 0 else 0)
```

It reads the project's `[input]` section. Exact matching, the `is_match` default, matters: with
`false`, `move_left` and `move_right` on the two directions of one stick axis would count as a
conflict. `event.is_action()` is loose by default.
Two actions that are never active at the same time (a menu action and a gameplay action) may
share a key; list such pairs instead of deleting the check.

## Check it

1. Run the binding audit and fix every line it prints. In Unity or Unreal, do the same review on
   the `.inputactions` JSON or by listing mapping-context keys.
2. Unit-test the pure parts headless with fixed inputs: deadzone outputs at 0, at the deadzone
   edge and on a diagonal; a buffered press fires once and expires after the window. Follow
   `godot-gdscript-headless-testing` for the runner and exit codes.
3. Grep gameplay code for raw key reads again; the count should be zero outside debug tools.
4. Rebind an action, relaunch and trigger it through the new binding. Check prompt
   glyphs while switching inputs and a second device if present. Virtual devices can
   catch binding and persistence bugs. Report physical-device checks separately.

## Gotchas

- **Edge vs held confusion.** A held check for jump re-fires every frame; an edge check for
  movement drops held input.
- **Per-axis deadzones** clip diagonals and snap movement to the axes. Use a radial deadzone.
- **A buffered press fires twice** because `consume` never clears it, or it fires after a
  respawn because nothing calls `clear()`.
- **A buffer that expires during hit-stop or pause** is counting wall-clock time
  (`Time.get_ticks_msec`). Use game time from the physics step.
- **Rebinding without conflict handling** lets two actions share a key, or strands the player
  by unbinding the menu. Detect conflicts and keep an unbindable way back.
- **WASD in the wrong place on AZERTY or QWERTZ**: bindings stored by key letter follow the
  layout. Store physical positions and show the layout's label.
- **A rebound gamepad button works only for player 1**: the captured event kept pad 0's device
  ID. Store bindings for all devices (Godot `device = -1`) unless pads are assigned on purpose.
- **Comparing InputEvents with `==`** is always false for two separate objects. Use
  `action_has_event` or `is_match`.
- **"Press Space" shown to a gamepad player.** Track the last device that sent input and swap
  glyphs on every change, without a restart.
- **Steam Input reports every pad as Xbox** when it is on for that controller, so name and ID
  checks pick the wrong glyphs. Ask Steam for the real type (details in the reference).
- **Hold-only actions, required chords and fixed sensitivity** block some players. Offer
  toggle vs hold, single-input alternatives and sensitivity settings.

## References

- `references/buffering-and-accessibility.md`: read when tuning buffer windows, choosing button
  glyphs per controller family (SDL3 positions, Steam Input), building touch controls, or
  reviewing an accessibility checklist for controls.

## Related skills

- `platformer`: coyote time, jump buffering, variable jump height and jump feel.
- `unity-input-system`, `unreal-enhanced-input`: engine input assets and APIs.
- `save-systems`: persisting bindings and input settings.
- `game-ui-ux`: menu focus and navigation; `camera-systems`: look sensitivity and invert.

## Version notes

Last verified: 2026-11-11.

- Godot 4.7: `Input.is_action_just_pressed` is true on the frame or physics tick of the press;
  `InputEvent.is_match(event, exact_match = true)`; `get_joy_info()` fills `raw_name`,
  `vendor_id` and `product_id` on Windows, Linux, macOS and iOS, and `steam_input_index` on
  desktop only (https://github.com/godotengine/godot/blob/4.7-stable/doc/classes/Input.xml).
- The binding audit and action buffer above were run on Godot 4.7.2 headless. Default deadzones,
  `is_match` and key labels (on a French layout) were checked on 4.8 on 2026-12-27.
