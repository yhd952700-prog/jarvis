---
name: game-ui-ux
description: "Designs a game's HUD and menu flow: scaling between screens, readable health bars, accessible controller navigation, event-driven HUDs and safe areas across devices."
version: 1.0.0
author: gamedev-skills contributors
license: Apache-2.0
source_tier: third_party
category: creation
capabilities: []
allowed-tools: []
metadata:
  upstream_repo: "gamedev-skills/awesome-gamedev-agent-skills"
  upstream_commit: 2edd54a2af7234030770e862b155057df79988be
  upstream_path: skills/disciplines/game-ui-ux/SKILL.md
  extraction: 'SKILL.md + references/*.md only; scripts/agents/assets/host references stripped; see skills/NOTICE.md'
---

> **Jarvis gate:** Local game drafts only; workbench shape/mascot locked, publish/spend Hughes-approved, verify on real screens/controllers.

# Game UI/UX

Fit the HUD to the devices and inputs the game supports. Use this guide for layout,
scaling, focus, screen flow and how UI listens to game state. For a specific widget or
engine property, start with the engine guide.

## When to use

- Building a HUD, a menu, an inventory or shop screen, or any overlay.
- Fixing UI that breaks at other resolutions, ignores safe areas, strands a gamepad user, or
  polls game state every frame.
- Structuring screen flow (title, game, pause, settings, confirm) as a stack.

**Not this skill:** widget APIs and themes (`godot-ui-control`, `roblox-ui`, Unity UGUI or UI
Toolkit through the Unity skills), visual juice (`game-feel`), conversation flow and choice
logic (`dialogue-systems`), rebinding screens' input logic (`input-systems`), UI art and icons
(`create-game-assets`).

## Workflow

1. **Inspect the project's UI first**: stretch or CanvasScaler settings, existing theme, fonts,
   the screen-switching code, and which input devices the game targets.
2. **Lay out with anchors and containers.** Anchor to edges, corners or centre; let rows,
   columns and grids place children. A hard-coded `(x, y)` is correct at one resolution only.
3. **Set one scaling policy for the whole UI**: a reference resolution (usually 1920x1080) that
   scales to fit, plus an aspect rule: `expand` and anchor HUD corners outward (default), or
   letterbox when the design truly needs a fixed frame.
4. **Inset critical UI to the safe area** (health, timers, prompts); decorative art may bleed.
   Reapply on resize and orientation change.
5. **Make every screen gamepad-navigable**: one control focused on open, neighbours fixed where
   the engine guesses wrong, a focus style distinct from hover, focus trapped inside modals.
6. **Model screens as a stack.** Push for overlays, pop for back; only the top screen takes input,
   and the screen below gets its focus back.
7. **Drive the HUD from events.** Subscribe to `health_changed`, `score_changed`; set the initial
   value once on connect, because signals do not replay.
8. **Verify with a runnable check, then on screens.**
   - Headless focus check: a script that opens each screen in turn and fails if
     `get_viewport().gui_get_focus_owner()` (Godot) or
     `EventSystem.current.currentSelectedGameObject` (Unity) is null.
   - Size sweep: launch at 1280x720, 2560x1080 and 1080x2340 (Godot: `--resolution WxH`; needs a
     display or `xvfb-run`, because the headless renderer draws nothing) and save a viewport
     screenshot at each. Inspect them for clipped or overlapping elements.
   - Try every menu without a pointer. Test initial focus, moving in each direction,
     Back and reopening the menu. Record any lost focus. Distinguish synthetic navigation
     from a physical gamepad check.

## Patterns

### 1. Anchors and containers

```gdscript
# Godot 4.7–4.8. Anchor the score to a corner; an HBoxContainer spaces the hearts.
func _ready() -> void:
    $Score.set_anchors_preset(Control.PRESET_TOP_LEFT)
    for i in lives:
        $Hearts.add_child(make_heart())
```

Unity UGUI: anchor the `RectTransform` to the corner and use a `HorizontalLayoutGroup`; set the
pivot to the same corner, or the element grows in every direction when its size changes.

### 2. Scaling settings

```text
Godot 4.7–4.8  project.godot [display]:
  window/stretch/mode="canvas_items"   window/stretch/aspect="expand"
  window/size/viewport_width=1920      window/size/viewport_height=1080
Unity 6.3  CanvasScaler: Scale With Screen Size, Reference Resolution 1920x1080,
  Match Width Or Height = 0.5 (1.0 if the layout must never clip vertically)
Unity 6.3  UI Toolkit: the same three settings live on the PanelSettings asset
```

### 3. Safe-area inset

For a full-window HUD using `canvas_items` and `expand`, put the controls inside a
full-rect `MarginContainer` named `Margin`. Use the window's actual overlap with the safe
area. Round inwards. Reapply when the viewport changes. If the OS reports an empty
rectangle during rotation, keep the last good layout and retry after the resize.

```gdscript
# Godot 4.7–4.8. Attach to the full-window Control.
extends Control

func _ready() -> void:
    if OS.has_feature("mobile"):
        get_viewport().size_changed.connect(_apply_safe_area)
        _apply_safe_area.call_deferred()

func _apply_safe_area() -> void:
    var win := Rect2(DisplayServer.window_get_position(), DisplayServer.window_get_size())
    _fit(Rect2(DisplayServer.get_display_safe_area()), win, get_viewport_rect().size)

func _fit(safe: Rect2, win: Rect2, ui_size: Vector2) -> void:
    if not win.has_area() or ui_size.x <= 0 or ui_size.y <= 0:
        return
    var inner := safe.intersection(win)
    if not inner.has_area():
        return
    var units := ui_size / win.size
    var first := (inner.position - win.position) * units
    var last := (win.end - inner.end) * units
    $Margin.add_theme_constant_override("margin_left", ceili(first.x))
    $Margin.add_theme_constant_override("margin_top", ceili(first.y))
    $Margin.add_theme_constant_override("margin_right", ceili(last.x))
    $Margin.add_theme_constant_override("margin_bottom", ceili(last.y))
```

On desktop, a usable screen rectangle can exclude a taskbar even during fullscreen
play. For letterboxing, intersect with the actual content rectangle before scaling.
For Unity UGUI use a full-screen parent, divide `Screen.safeArea` corners by screen
dimensions for `anchorMin` and `anchorMax`, zero offsets and refresh on changes.

### 4. Focus on open

```gdscript
# Godot 4.7–4.8. Focus something on open; fix neighbours only where the automatic guess is wrong.
func _on_screen_shown() -> void:
    $PlayButton.grab_focus()
    $PlayButton.focus_neighbor_bottom = $SettingsButton.get_path()
    $SettingsButton.focus_neighbor_top = $PlayButton.get_path()
```

Unity UGUI: `EventSystem.current.SetSelectedGameObject(playButton)` in `OnEnable`, with
`Navigation` set to Automatic or Explicit. UI Toolkit: call `Focus()` on the first element.

### 5. Event-driven HUD

```gdscript
# RIGHT: HUD reacts to a signal; it updates only when health actually changes.
func _ready() -> void:
    player.health_changed.connect(_on_health_changed)     # emitted by gameplay
    _on_health_changed(player.hp, player.max_hp)           # signals do not replay initial state
func _on_health_changed(current: int, max_health: int) -> void:
    # ratio maps 0..1 to the bar's configured range (default value range is 0..100).
    $HealthBar.ratio = clampf(float(current) / max_health, 0.0, 1.0) if max_health > 0 else 0.0
# WRONG: func _process(dt): $HealthBar.value = player.hp / player.max_hp  # polls every frame,
# couples UI to the player's internals, and runs work even when nothing changed.
```

## Gotchas

Continued in [references/overflow.md](references/overflow.md).
