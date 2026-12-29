# Mermaid audit (queue 128, 2026-12-29)

Object: mermaid-js/mermaid, about 9.1万 stars (queue snapshot),
text-defined diagrams rendered to SVG, 20+ diagram types.
Licence MIT (public sources verified; hosted Mermaid Chart is
a separate product, not taken). Design learned only, no code
copied, not installed, not run, not cloned. Trade is just one
job Jarvis does, not a singled-out core.

## Three piles
- Already stronger: approval gate/outbound always asks, Space
  isolation, no default model, spend caps, telemetry default
  off, shape locked, mascot family as-is, 3D/whiteboard
  judgements (queues 110-114, 127).
- Missing and worth learning (landed): diagram text is
  untrusted input; upstream securityLevel strict (default)
  encodes HTML in labels and disables click callbacks,
  antiscript/loose allow HTML and clicks, sandbox isolates in
  an iframe. Landed text-diagram admission judgement
  `render_value.judged_text_diagram/text_diagram_may_render`
  sole authority, stricter: named Space, registered diagram
  type only, strict/sandbox only, no click callbacks, no HTML
  labels, no external images, source <=50000 chars, nodes
  <=500, garbage reads None and never renders.
- Not learning: whole JS renderer as second diagram authority
  before wiring choice, loose security level, click callbacks
  into Jarvis actions, hosted chart service, unpinned CDN
  loading.
- Registered triggers: pinned-version upgrade judgement,
  accessible title/description admission, SVG export
  sanitisation proof, theme token admission, pending real
  diagram wiring.

## Seven hats / self-mockery / promise / blind draw
Owner-double cannot use a judgement as a diagram; opponent
author ships text diagrams in GitHub markdown today; evidence
judge accepts guard green only, not wiring; maintainer in a
year inherits another judgement brick; red team notes loose
mode is an XSS door; paying customer will not pay for a
judgement; roadside dog can tell nothing is installed.
Promise: real backend estimate 2026-12-31 to 2027-01-02
hangs on the wall unchanged, this batch does not repay it.
Blind draw: boundary 500 nodes/50000 chars renders, loose
and click cases refused by name (guard covered).

## Mockery (60 methods, every completion, incl. working method)
Method 2: theirs renders flowcharts in every README today,
Jarvis judgement repays this batch, real diagram wiring not
in the owner's daily use. Method 1: about 9.1万 stars MIT
installs and renders, against CI red / real backend not
connected / Windows unverified / no formal package / Release
zero, old four all owed. Working method: judgement bricks
keep stacking, claim format wrong once fixed by the worker,
journal mountain, real wiring not through, ci-watch report
still owed. Method 23: theirs npm installs and runs, Jarvis
download points at air. Method 29: diagrams and booking
flights, chatting, trade are the same level, none truly
connected.

Unverified: CI terminal, full conftest, real diagram wiring,
Windows real machine, upstream runtime, Hughes visual check.
