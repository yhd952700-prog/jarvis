## 4. Sweep every width, then look at every band

Run the sweep on every route first, with the command in [browsers.md](browsers.md#the-sweep). It names each failing width, the element at fault and each container crossing.

A failing width is where to look first. A `clamp()`, a wrapping grid or a long unbreakable string breaks in the middle of a band, where no breakpoint sits. A pass says nothing about awkward findings, such as a wrapped label or a lone card, so it never replaces looking.

Load each route fresh at each viewport. A person on a phone never resized a desktop window to get there, and code that reads the width at mount only runs on load.

A full-page capture of a phone layout arrives too small to read. [browsers.md](browsers.md#what-every-capture-needs) holds the order of a capture, including how to freeze the page so two captures of one width match. Open a route's hidden states at the widths where they exist and capture those too.

Look at both ends of every band on every route, and read each screenshot against the lists in [checks.md](references/checks.md). Where a screenshot cannot settle a question, such as the size of a tap target, measure the element in the page.

On a big app the sweep decides where screenshots go. Look at one route per layout at every width. Look at the rest at 320px, at the widest width, at the first, worst and last width of each failing run and at the two widths around each container crossing. Name the widths you skipped under what was not looked at.

Note each finding as you confirm it, with the widths it spans and the cause in the code. One cause is one finding, however many routes and widths it shows up on. [reporting.md](references/reporting.md) holds the output folder, the notes and the report format.

## 5. Capture the before screenshot while it is still broken

Take the before screenshot when you confirm the finding, never after the fix is in. Load the route at the width where the finding is worst, scroll to the elements at fault, outline them in red and save a viewport screenshot.

Record the viewport, the state and the outlined selectors in the notes. The after screenshot repeats them. Its scroll position may differ, since a fix moves things and the outline follows the element.

## 6. Fix the cause where it lives

Trace each finding to the line that causes it. A component that breaks on one route breaks on every route that renders it, so fix the shared component once.

Write the fix in the project's styling system, with its tokens and its existing breakpoints. A breakpoint the framework defines and the project has not used yet counts as existing. Follow the owner skill named in [checks.md](references/checks.md). Fix broken findings first, then awkward ones.

A fix repairs the layout at the failing widths and leaves the widths that worked looking as they did. A breakpoint that moves changes the band between its old and new place, and nothing else. These hide a finding and repair nothing:

- `overflow-x: hidden` on the root or a page wrapper.
- `display: none` on content or a control that the narrow layout has no room for.
- Smaller body or control text, `zoom` or `transform: scale()` to make content fit.
- `maximum-scale=1` or `user-scalable=no` in the viewport meta, which `better-accessibility` forbids.
- A new breakpoint at a device width, which `better-layout` rules out.

A fix that adds a scroll container follows **Hint at hidden content** in `better-layout`. `better-accessibility` says what the container needs for the keyboard to scroll it.

Where a finding you left causes others, list those under it and fix only what does not depend on it. Two causes that one change fixes are one finding.

Edit the working tree. Commit, push or open a pull request only when the request asked for it.

## 7. Capture again and compare

A fix at 390px can break 1280px. After the fixes, load every route a changed file renders, at every viewport, and record the sideways scroll again. A route that scrolls further than before was broken by a fix, so repair it or revert the fix.

Then look again at both ends of each band the fixes touched, beside the screenshots from the first pass. A fix can look worse than what it replaced and still scroll no further. A breakpoint a fix added brings two widths that have no first pass to compare with, so look at those. Repeat this step after every further round of fixes.

Run the project's type check, linter and build before the report, where it has them. Delete build output the run created, unless the project tracks it.

## 8. Capture the after screenshot and write the report

For each fixed finding, repeat its recorded viewport and state, outline the same elements in green and save the after screenshot. Where the fix changed the markup and a selector no longer matches, outline the element that replaced it.

Leave an overflow test for the routes and widths the run fixed, so those bugs cannot come back. [regression-test.md](references/regression-test.md) holds the test.

Write `report.md` in the output folder, in the format [reporting.md](reporting.md#the-report) gives.

End with one message, in this order:

1. **Where the evidence is.** The output folder and its `report.md`. Without a browser, one line saying nothing was rendered and which browsers you tried.
2. **What was fixed.** One line per finding with what a person saw, the widths and the file changed.
3. **What was left.** Findings reported and not fixed, each with the reason. A choice you made inside a fix that the person may want made differently goes here too, and needs no screenshot.
4. **Leads to check by hand.** Only without a browser. Each one names the route, the width and what to look for.
5. **What was not looked at.** Routes behind a sign-in, states you could not open, themes and locales the run skipped.
6. **What is uncommitted.** The files changed, including the overflow test, and the checks that passed or could not run.

## Without a browser, fix only what the source proves

With no browser there are no screenshots, so the run changes shape.

The route list, the viewport list, **Repair, never redesign** and **Fix the cause where it lives** still apply. The look, the evidence and the report folder do not. [no-browser.md](references/no-browser.md) holds what replaces them. It covers the source patterns to search for and the line between a certain finding and a lead.

Fix only what the declared values make certain at one of those widths, and report everything else as a lead. Write no output folder and no `report.md`. A report with no screenshots proves nothing.

## Before you finish

| Pattern | Fix |
| --- | --- |
| An outline left in the page, or a script in the repository other than the overflow test | Reload the page and delete what the run added |
| `overflow-x: hidden` added in the diff | Revert it and repair the constraint that overflows |
| `display: none` added to hide what overflows, or `zoom` or `transform: scale(` used to fit content | Revert it and repair the constraint |
| `user-scalable=no` or `maximum-scale=1` in the viewport meta | Remove it and repair the constraint |
