---
name: viewport-audit
description: "Audits your app at every width from phone to desktop, fixes what breaks or looks awkward and saves annotated before and after screenshots to your desktop."
license: MIT
source_tier: third_party
category: design
capabilities: []
allowed-tools: []
metadata:
  upstream_repo: "jakubkrehel/skills"
  upstream_commit: 0c1a63218beb7600046ab5e8b5bd6b6518468a36
  upstream_path: skills/viewport-audit/SKILL.md
  extraction: 'SKILL.md + references/*.md only; scripts/agents/assets/host references stripped; see skills/NOTICE.md'
---

> **Jarvis gate:** Read-only audit with screenshot evidence first; fixes local draft, workbench定版/mascot locked; publishing Hughes-approved; scripts/agents not extracted.

# Viewport audit

This skill sweeps every route of an app from a 320px phone to a wide desktop, then looks at each width where the sweep fails or the layout changes. It fixes what breaks or looks awkward there and saves an annotated before and after screenshot of each fix to the desktop.

It owns the sweep, the evidence and the report. The rule behind each fix belongs to `better-layout`, `better-typography` or `better-accessibility`. Stress testing one component in isolation is `break`, reviewing a diff is `interface-review` and reviewing one screen across every domain is `better-interface`.

## Seen at a width, not predicted

With a browser, a finding is something seen in a screenshot of the rendered page at a named width. Reading `w-[480px]` in the source is a reason to look at 320px, never a finding.

**Broken** means a person cannot read or reach something. It runs off the edge, is clipped, sits under other content or disappears between two breakpoints.

**Awkward** means everything works and a person would still notice. A button label wraps, a column holds one word per line, the last card sits alone on its row or half a wide window stays empty. An awkward finding names what a person sees. "Feels tight" names nothing.

The widths come from the project's own breakpoints and are exact. A route that holds at every width is a result, so change nothing there and say so.

## Repair, never redesign

Fix a finding when the remedy is a constraint. That means letting text wrap, capping a width, letting a track shrink, giving a table its own scroll container or moving a breakpoint to where the content stops fitting. Reusing a pattern the project already has at another width counts too. So does stacking what sat side by side, such as a sidebar that moves above the page it squeezed.

Leave it and report it when the remedy is a new design. A table that needs to become cards is the person's decision. So is a band that needs its own navigation pattern, such as a drawer or a tab bar, or a page that needs a different composition on a wide screen. Capture the before screenshot, explain what you saw and move on.

## 1. Find a browser and the running app

Screenshots come from the first of these that works:

1. `agent-browser`, when `agent-browser --version` answers.
2. Playwright, when the project already has it.

Install nothing. With neither, take no screenshots and follow **Without a browser, fix only what the source proves**.

[browsers.md](references/browsers.md) holds the commands for both. Start the project's dev server with its own command, or use the URL the request names. Open one page and take one screenshot before going further, so a browser that cannot launch fails now.

## 2. List the routes and the states behind a click

Read the router or the pages directory and list every route. Keep one URL per template, so `/blog/[slug]` is audited once, with the entry that has the longest content.

Then add the states a route hides behind one click:

- The navigation menu, at every width that shows a menu button.
- Each dialog, drawer and popover the route can open.
- A table or list with real rows in it. Seed data the way the project does when the route renders empty.
- A cookie bar or banner that covers part of the page. Audit with it showing, then dismiss it and capture what it hid.

Routes behind a sign-in need a session. Use the one the project documents for development, such as a seeded account or a bypass flag. Without one, audit the public routes and list the rest as not looked at. Never guess credentials, and never submit a form that writes data.

Say which routes and states the run covers, then carry on without waiting for an answer.

## 3. Take the widths from the project's breakpoints

A layout is most squeezed just above a breakpoint and most stretched just below the next one. Both ends of every band get tested, so each breakpoint contributes two widths, itself and 1px less.

Collect the breakpoints from the project's styles. Read the media queries, the theme or framework config and the responsive variants that appear in the markup. A breakpoint the config defines and nothing uses changes no layout, so leave it out. A media query in `rem` or `em` counts at the browser's default font size, 16px, whatever font size the root sets. A container query in `rem` counts at the real root size, `getComputedStyle(document.documentElement).fontSize`, which the sweep prints for each route. Check a conversion with `matchMedia` on the query at that width.

A container query breakpoint follows a container, so the sweep measures each container's width and prints the viewport widths where it crosses a threshold.

The viewport list holds 320px, 390px, both sides of each breakpoint, the two widths around each container crossing, 1920px and one phone in landscape at 844 by 390. Each width comes with a height typical of its device, 844px for a phone, 1024px for a tablet, 800px for a desktop and 1080px at 1920px. Add a width the project names as supported.

320px stays in the list whatever the project supports, because `better-accessibility` requires reflow there.

Continued in `references/overflow.md`.
