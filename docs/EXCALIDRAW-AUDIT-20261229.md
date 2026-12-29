# Excalidraw audit (queue 127, 2026-12-29)

Object: excalidraw/excalidraw, about 138k stars (queue snapshot),
infinite hand-drawn whiteboard, React editor component plus
hosted app. Licence MIT (public sources verified; LICENSE
verbatim not read, labelled unverified; Excalidraw+ hosted
workspace is a paid service, not taken). Design learned, no
code taken, not installed/run/cloned, no real account touched.
Trade is just one job Jarvis does, not a singled-out core.

## Three piles
- Already stronger: approval gate / outbound always asks,
  Space isolation, no default model, spend caps, telemetry
  off, shape locked, mascot family as-is, three.js sole 3D
  engine with pinned-version and scene-asset judgements.
- Missing and worth learning (landed): whiteboard scene
  admission `render_value.judged_whiteboard_scene /
  whiteboard_scene_may_open`, sole authority. Open JSON scene
  of typed elements, images embedded as base64, web embeds,
  PNG/SVG/JSON export, collaboration/share links E2EE with
  key in URL fragment (anyone with the full link joins).
  Stricter: named Space (wildcard refused), versioned format,
  elements 1-10000, embedded files <=32MiB, web embeds
  refused, sharing needs owner approval, key on server
  refuses the E2EE claim, garbage reads None, never opens.
- Not learning: whole React editor as second console
  authority, hosted cloud scenes, anyone-with-link default
  sharing, web embeds, generative-AI diagram default face,
  public shape libraries unpinned.
- Registered triggers: element-type registry admission,
  fractional-index conflict reconciliation, library pinning,
  export watermark/provenance, pending real whiteboard wiring.

## Verification
Guard red first (ImportError) then green 5; narrow regression
excalidraw+r3f+playcanvas 15 passed (--noconftest labelled,
terminal state by CI); ruff F,E9 clean. Blind draw: boundary
10000 elements/32MiB opens, 0 elements refused, wildcard
Space caught by blind draw and refused after fix.
Unverified: LICENSE verbatim, CI terminal, full conftest,
real whiteboard wiring, GPU, Windows real machine, upstream
runtime, Hughes visual check.

## Seven hats / promise / mockery
Self-mockery list: judgement brick, not a whiteboard; owner
cannot draw on it today; paying customer pays nothing for a
guard; wild dog sees no board. Promise: real whiteboard
after backend cutover review; backend estimate 2026-12-31 to
2027-01-02 on the wall unchanged, this batch does not repay.
Mockery (60 methods, incl. working method): method 2 their
board draws live with real users, Jarvis judgement repaid,
real board not wired to owner's day; method 1 about 138k
stars MIT installs and draws vs CI red / real backend not
connected / Windows unverified / no formal package / Release
zero, old four all owed; working method: audit judgements
pile into a mountain, claim format wrong once fixed by
worker, ci-watch report still owed; method 23 they download
and draw, Jarvis downloads air; method 29 whiteboard and
booking flights, chatting, trade same level, none wired.
