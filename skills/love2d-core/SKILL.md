---
name: love2d-core
description: "Builds and debugs LÖVE (Love2D) 11.x games in Lua: main.lua callbacks, conf.lua, fixed steps, crisp pixel-art scaling, love.filesystem saves and a scripted run. Use when main.lua calls love.*, or on blurry pixel art, the blue error screen or speed tied to frame rate. Not for Defold (`defold-core`) o"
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
  upstream_path: skills/other-engines/love2d-core/SKILL.md
  extraction: 'SKILL.md + references/*.md only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

> **Jarvis gate:** Local game draft only; Jarvis workbench定版 and mascot locked, publish/spend Hughes-approved, verify by real playtest.

# LÖVE (Love2D) Core

Build and debug a LÖVE game. New code targets **LÖVE 11.5**, the current stable release;
12.0 is unreleased and changes APIs, so do not copy 12.0 examples into an 11.x game.

## When to use

- Starting a LÖVE game, or fixing its loop, timing, input, drawing, scaling, saving or
  screen flow.
- Any folder with `main.lua` calling `love.*`, a `conf.lua`, or a `.love` archive.

**When not to use:** Defold (also Lua, but `game.project` and `.script` files); physics
joints, shaders and networking beyond pointers; portable design owned by related skills.

## Workflow

1. **Read `conf.lua` first.** `t.version` names the target LÖVE version and `t.identity`
   the save folder. Keep the project's version; ask before porting between 0.10, 11 and 12.
2. **Load once, draw often.** Create images, fonts, canvases and sounds in `love.load` (or
   a loader), never inside `love.draw` or `love.update`.
3. **Simulate in steps.** Scale motion by `dt`; for physics, collisions or replays use the
   fixed-step accumulator below.
4. **Wrap world drawing in `push`/`pop`** and draw the HUD after `pop`, in screen space.
5. **Verify.** Run the example under a timeout. Read its output and open the screenshot
   in the save directory. Check actual controls and audio where supported. Be specific
   about what you ran and any untested hardware.

## A runnable example

In a new folder, save the first block as `conf.lua` and the second as `main.lua`. Use the
left and right keys. The example draws its own sprite and uses a separate save identity.

### conf.lua with an error-exit hook

```lua
function love.conf(t)
    t.version = "11.5"               -- warns when run on another LÖVE version
    t.identity = "love-skill-demo"           -- save folder name; set it before the first release
    t.window.width, t.window.height = 960, 540
end

-- Under --frames, print errors and exit 1 instead of showing the blue error screen.
-- conf.lua runs before main.lua, so this also catches syntax errors in main.lua.
local argv = table.concat(arg or {}, " ")
if argv:find("--frames", 1, true) or argv:find("--shot", 1, true) then
    function love.errorhandler(msg)
        print("ERROR: " .. tostring(msg) .. debug.traceback("", 2))
        return function() return 1 end
    end
end
```

### main.lua with a fixed step and a scripted run

```lua
local STEP = 1 / 60
local acc = 0
local check = { frames = nil, shot = nil, count = 0 }
local W, H = 320, 180
local player, canvas
local cam = { x = 0, y = 0 }

function love.load(args)             -- args: command-line arguments after the game folder
    for i, a in ipairs(args) do
        if a == "--frames" then
            local n = tonumber(args[i + 1])
            assert(n and n > 0 and n % 1 == 0, "expected positive --frames count")
            check.frames = n
        elseif a == "--shot" then
            check.shot = assert(args[i + 1], "missing screenshot filename")
        end
    end
    assert(not check.shot or check.frames, "--shot needs --frames")
    love.graphics.setDefaultFilter("nearest", "nearest")
    canvas = love.graphics.newCanvas(W, H)
    player = { x = 100, y = 100, speed = 120 }            -- pixels per second
end

local function step(dt)
    local dx = (love.keyboard.isDown("right") and 1 or 0)
             - (love.keyboard.isDown("left") and 1 or 0)
    player.x = math.max(8, math.min(W - 8, player.x + dx * player.speed * dt))
end

function love.update(dt)
    if check.frames == check.count then
        print("RUN OK frames=" .. check.count .. " save=" .. love.filesystem.getSaveDirectory())
        check.frames = nil
        love.event.quit(0)
        return
    end
    if check.frames then dt = STEP end  -- repeatable scripted run
    acc = acc + math.min(dt, 0.25)   -- clamp stalls so the loop cannot spiral
    while acc >= STEP do
        step(STEP)
        acc = acc - STEP
    end
    check.count = check.count + 1
end

function love.draw()
    love.graphics.setCanvas(canvas)
    love.graphics.clear(0.1, 0.1, 0.12)
    love.graphics.push()
    love.graphics.translate(-math.floor(cam.x), -math.floor(cam.y))  -- whole pixels
    love.graphics.setColor(1, 0.7, 0.25)
    love.graphics.circle("fill", math.floor(player.x), math.floor(player.y), 8)
    love.graphics.pop()              -- every push needs a pop, even on an early return
    love.graphics.setColor(1, 1, 1)
    love.graphics.print("Move with left and right", 8, 8)  -- screen space
    love.graphics.setCanvas()

    local w, h = love.graphics.getDimensions()
    local s = math.max(1, math.floor(math.min(w / W, h / H)))  -- integer scale only
    love.graphics.draw(canvas, math.floor((w - W * s) / 2), math.floor((h - H * s) / 2), 0, s, s)
    if check.frames == check.count and check.shot then
        love.graphics.captureScreenshot(check.shot)
    end
end
```

Use `love.keypressed(key, scancode, isrepeat)` for one-off actions. Sample
`love.keyboard.isDown` inside `step` for held movement. Keep the direction keys
released for a stationary capture. For a replay, drive `step` from a fixed input trace.

For saves, write data with `love.filesystem.write("save.json", text)`. Read it with
`love.filesystem.read` and use your project's JSON decoder. Avoid executing saved data.

## The check to run

```sh
love --version
timeout 30 love . --frames 120 --shot frame.png; echo "exit=$?"
```

Expect `RUN OK` and exit 0; exit 1 prints the Lua error and traceback; exit 124 means the
game hung or the error hook is missing. The PNG is in the printed save directory, not the
project folder. On a Linux machine without a display, run `xvfb-run -a love . …`; if OpenAL
cannot open a sound device there, point `ALSA_CONFIG_PATH` at a file containing
`pcm.!default { type null }`.

## Gotchas

> Continued in references/overflow.md.
