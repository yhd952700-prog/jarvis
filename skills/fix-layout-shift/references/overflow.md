# Overflow


```js
() => {
  window.__shifts = [];
  new PerformanceObserver((list) => {
    for (const e of list.getEntries()) {
      window.__shifts.push({
        t: Math.round(e.startTime),
        value: e.value,
        afterInput: e.hadRecentInput,
        sources: e.sources.map((s) => ({
          node: selectorPath(s.node),
          interactive: !!s.node?.parentElement?.closest("a, button, input, select, textarea, [role=button], [role=tab]"),
          from: s.previousRect,
          to: s.currentRect,
        })),
      });
      e.sources.forEach((s) => flash(s.currentRect));
    }
  }).observe({ type: "layout-shift", buffered: true });
};
```

`selectorPath` names the element and two ancestors by tag, id, first three classes, and `data-testid`, never by their text: the page renders other people's content, and you'll read this report (Hard Rule 6). `flash` draws a fixed-position 3px red outline over the rect and fades it after about a second.

Then write `out/layout-shift/<label>/report.md`: a table with each page, width, CLS on load, the number of shifts, how many moved an interactive element, and how many came after input, followed by every shift with its time, score, and each element's selector and its rect before → after. Compute CLS the way Chrome does: the largest session window of shifts without recent input, where shifts are less than 1s apart and the window is at most 5s long.

Write the harness once, before any fix, and run it with the label `before`. Phase 6 runs the same file unchanged. If the harness changes between runs, the comparison measures the harness.

Without a browser, use the DevTools Performance panel (Layout Shifts track) and the "Layout Shift Regions" rendering option, or reason from the code using [CATALOG.md](CATALOG.md), and say which findings you measured and which you inferred.

**Completion criterion:** every route has a report at both widths, and you've watched every video, not just read the numbers (Hard Rule 5).

### Phase 3 — Record the shifts after interaction

Add every main flow from Phase 1 to the harness: after the load settles, mark the phase as `flow` so the report separates these shifts from load shifts, drive the steps with Playwright locators (`getByRole`, `getByLabel`), then wait for `networkidle` and 3 more seconds. Shifts during a flow are flagged `afterInput` when they land within 500ms of an input; those are often expected (Hard Rule 3), so judge each one: did the user ask for this movement, right now?

Then check the cases a harness can't drive for you. Each one is a shift users hit after the page has loaded:

- Submit a form with errors. Does the error text push the button down?
- Click every button whose label changes (Save → Saving…, Copy → Copied!). Does it resize?
- Let every counter, timer, price, and relative timestamp update. Does the text around it move?
- Hover every link and tab. Does anything get bold, gain a border, or grow?
- Open every dialog and menu. Does the page behind jump when the scrollbar disappears?
- Scroll to the bottom of every infinite list and wait. Does the content you were reading move?
- Leave the app open past a toast, a "new version" banner, or a cookie notice.

**Completion criterion:** every flow has run, and every item above has been checked on every surface that has it.

### Phase 4 — Diagnose

For each shift, name the cause. The report says *what* moved; the cause is usually the thing *above or beside it* that changed size. Look up the cause in [CATALOG.md](CATALOG.md). Load it now. It covers fonts, images and media, async data, skeletons, text and numbers, interaction states, overlays and scrollbars, viewport units, server rendering and hydration, scroll position, and third-party content, each with how it shows up, why, and the fix.

Group shifts by cause. Twelve shifted rows on six pages are often one `<Avatar>` without dimensions, and one fix.

**Completion criterion:** every shift has a cause from the catalog or a written explanation, and shifts with the same cause are grouped.

### Phase 5 — Fix

Fix each cause, at its source, in the project's conventions: in the shared component, not on each page that uses it. Each fix makes the final size known before the content arrives (Hard Rule 2).

**Completion criterion:** every cause has a fix applied, and none of the fixes hides, fades, or delays content.

### Phase 6 — Prove it

Run the same harness, unchanged, with the label `after`. Then put each pair of videos side by side, before on the left and after on the right, with ffmpeg on the PATH:

```bash
ffmpeg -i before/home-mobile.webm -i after/home-mobile.webm \
  -filter_complex "[0:v]pad=iw+24:ih:0:0:white[l];[l][1:v]hstack=inputs=2,pad=ceil(iw/2)*2:ceil(ih/2)*2" \
  -c:v libx264 -crf 18 -pix_fmt yuv420p -movflags +faststart compare/home-mobile.mp4
```

That gives one `out/layout-shift/compare/<route>-<width>.mp4` per page. Watch each one. If a red outline still flashes on the right, the fix didn't land: go back to Phase 4 for that shift.

Without a browser, record both states with the same throttling in DevTools and say so.

**Completion criterion:** every fixed shift is gone in the after video, and no new shift appeared anywhere else.

## Required Output Format

### Part 1 — What moved

One row per cause, worst first. Severity: **Mis-tap** (an interactive element moves while it's tappable, so the user can hit the wrong thing), **Jump** (visible content moves with nothing the user did to explain it), **Jitter** (small or repeated movement: text width changing as a number updates, a 1px border on hover).

| # | Severity | Where | What moved | Cause | Fix | Before / after |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Mis-tap | `/projects` mobile | "New project" button, 64px down at 2.1s | Usage banner loads above it with no reserved space | Reserve the banner's height while it loads (`Banner.tsx:22`) | `compare/projects-mobile.mp4` |
| 2 | Jump | every page | Whole page, 3px at 1.4s | Inter swaps in over a fallback with different metrics | Fallback `@font-face` with `size-adjust` + overrides (`layout.tsx:8`) | `compare/home-desktop.mp4` |
| 3 | Jitter | `/billing` | Plan total and the button next to it | Proportional digits as the price updates | `tabular-nums` on the price (`Price.tsx:14`) | — |

Every row has a `file:line` for the fix.

### Part 2 — What changed and why

One short paragraph per fix: what you changed, why it removes the cause, and any trade-off (a reserved space that's sometimes empty, a skeleton that now matches the content's size exactly).

### Part 3 — What couldn't be fixed here

Shifts whose cause sits outside the code: a third-party embed, an ad slot, a backend that returns an unpredictable number of items. Say what reduces each one (a reserved slot, a placeholder) and what it would take to fix it properly.

Close with the before/after CLS per page and where the videos are.

## Invocation Variants

| Invocation | Behavior |
| --- | --- |
| *(no target)* / `my app` | Full workflow over every route and main flow |
| `<route or component>` | Same workflow, scoped to that page or every page that uses the component |
| `audit only` | Phases 1–4 and the report, no fixes; the user picks what to fix |
| `fix all` / `fix 1, 3` | Apply the named fixes from the last report, then Phase 6 |

## Tone

Plain and visual. A layout shift is easiest to understand on video, so point at the video. Name what moved, by how much, when, and why. Don't moralize about Core Web Vitals scores: the user cares that the button moved, not that a number went over 0.1.

---

Before/after examples and docs for this skill: https://aiforui.dev/skills/fix-layout-shift