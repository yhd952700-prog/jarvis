both images for structure: a glow too high, wrong stacking, a missing stroke. Fix structure, never sub-pixel offsets. A flat PNG source gets a visual comparison and a plainly stated limit instead of a dB target.

## Step 4: Motion

> in full. Do not work from memory — that section is the source of truth for this step.

## Step 5: Capture

The page must expose the capture contract (fidelity section): `?capture` stops `requestAnimationFrame`, exposes `window.__start()`, `window.__tick(dt)` and `window.__lt`, and sets `window.__mark` on state changes.

```bash
```

It steps a fake clock in whole milliseconds averaging 1000/60, records 15 PRE frames before `__start`, one full cycle from frame PRE − 1 (the empty state), and 10 frames past it. It writes `cap/frames/`, `cap/still.png`, `cap/mask.png` and `cap/capture.json`, and prints `CAPTURE_OK`. The mask paints every element marked `data-motion-clip` (each clip container, per the fidelity section). `MOTION_CONTRACT_MISSING`: add the capture mode and rerun.

## Step 6: Motion checks (before any export)

```bash
```

The phase defaults follow the cycle: dissolve at cycle − 1.0 s, empty beat from cycle − 0.4 s, intro landed at 2.4 s. When your plan's phases differ, add `--dissolve-at`, `--empty-from` and `--intro-end` in seconds. One `MOTION_CHECK:` line each, then `MOTION_RESULT: clean` or `<n> failed`:

- **seam**: the window's first frame equals the frame one cycle later.
- **empty-beat**: every empty-beat frame equals the frame before `__start`; catches JS state the reset missed, which the seam cannot see.
- **rest**: the last frame before the dissolve equals `still.png`: every story came back to the design. A story that leaves an inline `translate(0)` on an element fails this; clear the inline style at rest.
- **overflow**: outside the mask, nothing moves. App frame: every frame equals the empty first frame. Cards: every story frame equals the still. `--mask-grow <px>` covers shadows.

Read `cap/contact-sheet.png` for ghosting, pops, content moving ahead of its card, and stories too timid to see. Fix, recapture and recheck until it is clean; when a fix changes nothing, report what still fails, unexported. `FFMPEG_MISSING`: relay its install line and stop.

## Step 7: Export and report

On a session's first design, show the contact sheet before exporting so the direction is cheap to correct.

```bash
```

It writes `<name>-x.mp4` (H.264, 60 fps, CRF 15, long side up to 1920), `<name>-loop.gif` (960 px wide, 20 fps) and `<name>-800x500.gif`. For the 800×500, frames with wide empty borders (most card and bento frames) crop to the content with about 40 px of margin at exactly 1.6:1 (add `--crop w:h:x:y` in capture pixels); a frame its content fills is fitted and padded with `--pad`; a photo background always crops. A heavy GIF lowers `--gif-fps` or `--small-fps` (12) before its size.

Report: still fidelity (frame and worst container PSNR), each check's result, the three files with size, dimensions, frame rate and duration, and anything not reproduced exactly, named plainly. Offer to copy the exports into the project.

## Important Rules

1. **The design is the brief.** Stories start and end on the exact design; the still equals the reference.
2. **Never encode before Steps 3 and 6 pass**, or before the user accepted a named exception.
3. **Use the configured state root.** All motion artifacts go to `$GSTACK_STATE_ROOT/projects/$SLUG/designs/`.
4. **Never record in real time.** Only the capture contract and the fake clock produce frames.
5. **The background never moves**, blurs, fades or recolours.
6. **Never print, echo or commit a Figma token.**
