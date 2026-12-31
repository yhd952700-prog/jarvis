# Overflow

parent selector and index), `nudge` (dx/dy px offsets the human applied by
dragging with Alt or arrow keys; translate to margin or alignment, not
`position: relative`), `remove`, and `style` (`property`, computed `before`,
`after`; `after: null` means they deleted the property, so border → none,
box-shadow → none, padding → 0). An edit flagged `stale: true` could not be
re-applied after one of your reloads; ask about it rather than guessing.

### 4. End

`ecc-ui-canvas end <file>` closes a session you opened and no longer need.
`{"status":"ended","endedBy":"user"}` means the human closed it without
saving: stop polling and do not reopen unless asked (`open --reopen`).

## What the Human Can Do

Edit mode (default): click selects, with hover and selection outlines and a
size badge; double-click edits text; corner and edge handles resize (images
keep their ratio unless Shift is held); dragging reorders among siblings or
into another container with an insertion marker; Alt-drag or arrow keys
nudge (Shift for 10 px); Delete or Backspace removes; Enter steps into the
first child, Shift+Enter to the parent, Tab between siblings; Cmd/Ctrl+Z and
Shift+Cmd/Ctrl+Z undo and redo. The inspector shows the selected element's
breadcrumb and grouped slider rows (size, fill, text, spacing, border,
effects). Drag a slider, or double-click a value to type one (sanitized and
clamped; arrow keys step). A color swatch opens hue, saturation, lightness,
and alpha sliders; the hex field also takes rgb() or a color name; the x
button clears a property.

Interact mode (Cmd/Ctrl+I): clicks, hovers, and keyboard reach the component
so they can try the tabs, toggles, and animations exactly as a user would.
A pause button freezes animations and transitions for inspection.

Viewport bar: desktop (fills the stage), mobile (iPhone-class 393×852 with a
device frame), or exact width × height; a rotate button swaps the two. The
preview scales down only when the stage is smaller than the chosen size,
never the other way, so media queries are honest.

## Rules

- One self-contained `.html` file per component. Markdown is not accepted;
  use `plan-canvas` for documents.
- Edit the artifact file to revise. The canvas live-reloads on save and
  restores the human's pending edits, selection, and scroll. Never re-run
  `open` to refresh.
- Never apply `pendingEdits` from a `chat` item into the file. Apply edits
  only from an `edits` or `finish` payload, from `exportPath`.
- Reply in the canvas (`await --reply`), not only in the terminal, while the
  session is open.
- The exported `.edited.html` and `.edits.json` files (including the
  per-Apply `.apply-<batch>.*` pairs) are review artifacts, not production
  code. Do not commit them unless the repo keeps previews; delete the
  `.apply-*` pairs once the mockup is updated.
- The server is loopback-only, idles out after 30 minutes
  (`ECC_PLAN_CANVAS_STATE_DIR`). `ECC_CANVAS_AGENT` overrides the detected
  harness name shown in the browser.

## Examples

**Redesign with preview before commit**

```bash
# user: "Make the pricing card friendlier, then show me before you commit."
# → write .claude/previews/pricing-card.html using tokens from src/styles/tokens.css
ecc-ui-canvas open .claude/previews/pricing-card.html --title "Pricing card"
ecc-ui-canvas await .claude/previews/pricing-card.html
# → {"status":"feedback","items":[{"kind":"chat","text":"change this to dark gray in the brand colors","anchor":{"selector":"#pricing-card",…},"pendingEdits":[…]}]}
ecc-ui-canvas typing .claude/previews/pricing-card.html --state thinking
# → edit the file: background: var(--gray-800)
ecc-ui-canvas await .claude/previews/pricing-card.html --reply "Card background is now --gray-800."
# → {"status":"feedback","sessionEnded":true,"items":[{"kind":"finish","editCount":5,"exportPath":"…/pricing-card.edited.html",…}]}
# → read the export, port the look into src/components/PricingCard.tsx, commit
```

**Mobile check of an existing component**

```bash
ecc-ui-canvas open .claude/previews/sidebar.html --viewport mobile
ecc-ui-canvas await .claude/previews/sidebar.html
```

## Anti-Patterns

- Opening the real app's URL. The canvas serves one local file; mock the
  component instead.
- Building the mockup with a framework build step. Plain HTML renders in
  milliseconds and reloads in under a second; that is the point.
- Re-applying `pendingEdits` yourself, then watching the canvas apply them
  again.
- Polling with `--timeout-ms` in a loop; leave the plain `await` running.
- Letting a `chat` request sit. The human is watching the preview; signal
  `typing --state thinking` and move.
- Committing `*.edited.html` or `*.edits.json`.
