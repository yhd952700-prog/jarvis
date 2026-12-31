- **Pixel art looks blurry** → images default to linear filtering. Call
  `love.graphics.setDefaultFilter("nearest", "nearest")` before creating images, fonts or
  canvases (earlier objects keep `linear`), draw to a low-resolution canvas, scale it by a
  whole number, and round camera offsets.
- **`Maximum stack depth reached (more pushes than pops?)`** → a `push` without a matching
  `pop`, often skipped by an early `return` in `love.draw`. The stack survives across frames
  and holds 128 entries, so one unmatched `push` per frame fails about 128 frames (~2 s at
  60 fps) after the bad code first ran. `Minimum stack depth reached` is the reverse.
- **Save file missing from the project folder** → `love.filesystem.write` only writes to the
  save directory (`love.filesystem.getSaveDirectory()`, named by `t.identity`; on Linux
  `~/.local/share/love/<identity>`). The game folder is read-only. Changing `t.identity`
  after release orphans players' saves.
- **A module's state resets or is duplicated** → it was required with two spellings.
  `require("screens.menu")` and `require("screens/menu")` load two separate copies. Always
  use dotted paths from the game root.
- **Same "random" level every run** → LuaJIT's `math.random` is not seeded at startup, while
  `love.math.random` is. Use `love.math.random` (or `love.math.newRandomGenerator(seed)` for
  replayable runs).
- **Speed changes with frame rate, or objects tunnel after a stall** → scale by `dt`, clamp
  `dt`, and step physics and collisions at a fixed rate.
- **The game freezes on the blue error screen in a scripted run** → the default error
  handler waits for the user. Use the `conf.lua` hook above so errors print and exit 1.
- **Colours come out white or fully opaque** → 11.x colours are 0–1. `setColor(128, 234,
  255)` draws white; use `love.math.colorFromBytes(128, 234, 255)` for byte values.
- **Everything is tinted after one `setColor`** → colour is global state. Reset with
  `love.graphics.setColor(1, 1, 1)` before drawing images and text.
- **`love.conf` has no effect** → it must be in `conf.lua`, which runs before `main.lua`.
- **Holding a key fires `love.keypressed` once** → key repeat is off by default.
  `love.keyboard.setKeyRepeat(true)` enables it; repeats arrive with `isrepeat == true`.
- **Memory climbs and frames slow down** → `newFont`, `newImage` or `newCanvas` is called
  every frame. Create them once and reuse them.

## References

- Read `references/state-stack.md` when the game needs menus, pause overlays or several
  screens: a complete push/pop screen manager with delegated callbacks and example screens.

## Related skills

- `save-systems` — save formats, slots and migration; `input-systems` — rebinding and
  gamepads.
- `defold-core` — the other Lua engine in this catalog; `pygame-core` — the same loop in
  Python.

## Version notes

Example tested 2026-12-14 on Linux with the 11.5 AppImage, offscreen SDL driver and
null audio. The tests check screenshot output and nonzero exits for bad input or code.

- LÖVE 11.5 (2023-12-03) is the latest stable release; 12.0 has no stable release yet.
- The patterns, the check commands and the behaviour in Gotchas (filters, `require`
  spellings, seeding, push/pop errors across frames, save directory, error hook,
  `colorFromBytes`, key repeat) were run with the official LÖVE 11.5 x86_64 AppImage under
  Xvfb. Taken from the wiki only: `t.window.vsync` is a number since 11.0 and
  `love.math.colorFromBytes` arrived in 11.3.
- Sources: [LÖVE releases](https://github.com/love2d/love/releases),
  [love2d.org](https://love2d.org/), [11.5 `love.run`
  source](https://github.com/love2d/love/blob/11.5/src/modules/love/callbacks.lua),
  [love.filesystem](https://love2d.org/wiki/love.filesystem),
  [love.graphics.setDefaultFilter](https://love2d.org/wiki/love.graphics.setDefaultFilter),
  [Config Files](https://love2d.org/wiki/Config_Files).
