---
name: ebitengine-game
description: "Creates, debugs and packages 2D games in Go with Ebitengine v2: a play-and-retry loop, input, pixel-art scaling, text, audio and desktop, WASM or mobile builds. Use when go.mod requires ebiten/v2 or the user wants a game in Go, or on blurry pixel art, missed key presses or stutter. Not for engine pa"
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
  upstream_path: skills/ebitengine/ebitengine-game/SKILL.md
  extraction: 'SKILL.md + references/*.md only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

> **Jarvis gate:** Local game draft only; Jarvis workbench定版 and mascot locked, publish/spend Hughes-approved, verify by real playtest.

# Ebitengine game

Deliver a game that is understandable, responsive and complete at the requested scope. A
scaffold, a clean build or a good screenshot alone is not a finished game. For a focused
fix, keep the project's design and touch only the affected behaviour.

The bundled starter targets **Ebitengine v2.10.7 / Go 1.25+**. Keep an existing project's
versions unless an upgrade is needed and authorized, and check the pinned version's API
before using newer or experimental APIs. Only the bundled scripts and starter are tested
deliverables; reference snippets are patterns to adapt.

## Delivery workflow

1. **Inspect and decide.** Read repository instructions, `go.mod`, the `RunGame` entry
   point and existing tests and assets. For a new game, read
   [Design and quality](references/design-and-quality.md). Settle the player's goal,
   repeated decision, consequence, end/retry path, look, platform and inputs; infer
   defaults and ask only about choices that change the product. Write a short brief with
   observable acceptance criteria into the project.
2. **Build a representative playable slice.** Make the central interaction and its
   feedback work with the intended controls and look before adding content. Calibrate
   content against what the player can actually do. For an art set, fix perspective,
   scale, anchors and palette first ([Assets and animation](references/assets-and-animation.md)).
3. **Complete and refine.** Implement the promised start → play → outcome →
   retry/continue loop (or the right persistent/sandbox loop). Refine hierarchy,
   animation, sound, difficulty and transitions in context, reading only the references
   for the systems you use. Fix the defects you find within this delivery.
4. **Verify the product** with the commands under Verification: rules and transitions in
   tests, real input paths, rendered states at important moments, and every promised
   target built. Include failure/retry and boundary cases. For multi-step scripted
   interactions, pair each image with the game state at the same tick
   ([Playtest diagnostics](references/playtest-diagnostics.md)).
5. **Hand off.** Give launch/build instructions, actual artifact paths and asset licences.
   Pair scripted routes with real input when possible. Record frame timing or audio on
   a supported device for changes to feel or mix. Identify hardware checks a headless run
   cannot cover. Seek permission for publishing, purchases and uploads.

## Starting a project

Run the scripts from this skill's directory (set `skill_dir` to where it is installed):

```sh
python3 "$skill_dir/scripts/new_game.py" --out mygame \
  --module example.com/mygame --title "My Game"
cd mygame
go mod tidy
go test ./world/...
```

The starter is a small **platformer** that demonstrates scenes, action input, text, sound,
a camera, pause and scripted capture. It is an integration example, not a template for
every genre: a puzzle or card game should drop gravity, jumping, camera scrolling and the
platformer HUD. Existing projects rarely need it. `--ci` adds a GitHub Actions workflow
and its tools; read its triggers, targets and release steps before enabling it. For a
macOS release, `scripts/package_macos_app.py` assembles a (universal) `.app` from built
binaries; run it with `--help` first, and sign and notarize separately on a Mac.

## Loop and resource contracts

| Method | Responsibility | Important distinction |
| --- | --- | --- |
| `Update() error` | Sample actions, advance simulation, apply scene changes, trigger event audio | 60 fixed ticks/s by default. Catch-up updates, focus pauses and slow machines change the real schedule. |
| `Draw(screen *ebiten.Image)` | Render the state the updates produced | Not one call per tick. Never advance gameplay, consume input edges or start sounds here. |
| `Layout(outsideW, outsideH int) (int, int)` | Choose the logical size for rendering and input | Fixed and responsive designs are both valid; check small windows, aspect ratio and readability. |

- Express durations in ticks or an explicit fixed `dt` (30 ticks = 0.5 s at 60 TPS).
- Return `ebiten.Termination` from `Update` for a clean stop; propagate other errors out of
  `RunGame`.
- Decode images and parse font sources once; reuse offscreens and hot-path slices.
- Keep rules apart from device and GPU code so they are testable. A small game does not
  need an ECS, scene stack or service layer.

## Essential Ebitengine choices

- **Input:** map devices to actions in `Update`; separate held, pressed and released;
  check gamepad availability and apply stick dead zones. [Input](references/input.md).
- **Rendering:** `GeoM` operations apply in call order. Choose sampling deliberately for
  pixel art versus smooth art. A custom final-screen transform needs matching pointer
  conversion. [Rendering](references/rendering.md).
- **Text/UI:** keep a suitable existing bitmap or atlas renderer; new outline-font code uses
  `text/v2` with fonts that cover the shipped scripts (and their licences). Measure real
  strings and check focus and long text. [Text/UI](references/text-and-ui.md).
- **Audio:** one `audio.Context` per process; match sample rate and PCM format; give
  overlapping effects their own players. [Audio](references/audio.md).
- **Systems:** tweens, particles, shake, physics and map loaders are optional helpers for
  the central interaction. [Gameplay systems](references/gameplay-systems.md).
- **State:** queue external callbacks into `Update`, make reset/retry complete, split
  gameplay and cosmetic randomness, and test saves when persistence is promised.
  [Architecture/testing](references/architecture-and-testing.md).

## Verification

Run from the game directory and keep `go.mod` and `go.sum`. `-buildvcs=false` avoids
depending on surrounding Git metadata.

```sh
go vet ./...
go test ./world/...   # the starter's GPU-independent rules; run your other packages too
python3 "$skill_dir/scripts/check_ebitengine.py" .
go build -buildvcs=false -o game .
```

Run the checker after changing loop, input or audio code or when reviewing old APIs. It is
a read-only text scan: warnings (deprecated APIs, `ReadPixels`, work in `Draw`) need a look
in context, and notes (ambiguous `.At()` calls the scanner cannot type) never fail
`--strict`. `--json` prints the shared checker schema with `note_count` and `notes`;
`--max-issues N` caps the report without changing totals. A clean result proves neither
correctness nor quality.

Capture the starter with `-demo -shot frame.png -shot-tick 240`. On Linux, use a virtual
display and, if there is no sound card, a null ALSA device without touching `HOME`:

```sh
audio_config=$(mktemp)
printf 'pcm.!default { type null }\n' > "$audio_config"
ALSA_CONFIG_PATH="$audio_config" xvfb-run -a ./game \
  -demo -shot frame.png -shot-tick 240
rm "$audio_config"
```

Open the PNG, then capture other states that matter: first play, a busy moment, failure and
the outcome screen. Once the game differs from the template, update the scripted actions and
capture points; the template demo proves nothing about another loop. Tests that initialize
graphics need `xvfb-run -a` on Linux. For injected input and replay tests, v2.10's opt-in
`exp/vmhost` is covered in [Architecture/testing](references/architecture-and-testing.md).

Build only the promised targets, for example:

```sh
GOOS=windows GOARCH=amd64 go build -buildvcs=false -o game.exe .
GOOS=js GOARCH=wasm go build -buildvcs=false -o game.wasm .
```

> Continued in references/overflow.md.
