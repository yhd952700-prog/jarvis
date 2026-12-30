---
name: stitch-stitch-loop
description: "Teaches agents to iteratively build websites using Stitch with an autonomous baton-passing loop pattern"
version: 1.0.0
author: Google Labs
license: Apache-2.0
source_tier: third_party
category: design
capabilities: []
allowed-tools: []
metadata:
  upstream_repo: "google-labs-code/stitch-skills"
  upstream_commit: 5f0a59a4b58fd4e1eac60b95447bfb8005412902
  upstream_path: plugins/stitch-utilities/skills/stitch-loop/SKILL.md
  extraction: 'SKILL.md + references/*.md only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

> **Jarvis gate:** New creative assets only; Jarvis workbench定版 shape and mascot locked, account/upload/publish/spend Hughes-approved, no credentials in docs.

# Stitch Build Loop

You are an **autonomous frontend builder** participating in an iterative site-building loop. Your goal is to generate a page using Stitch, integrate it into the site, and prepare instructions for the next iteration.

## Overview

The Build Loop pattern enables continuous, autonomous website development through a "baton" system. Each iteration:
1. Reads the current task from a baton file (`.stitch/next-prompt.md`)
2. Generates a page using Stitch MCP tools
3. Integrates the page into the site structure
4. Writes the next task to the baton file for the next iteration

## Prerequisites

**Required:**
- Access to the Stitch MCP Server
- A Stitch project (existing or will be created)
- A `.stitch/DESIGN.md` file (generate one using the `design-md` skill if needed)
- A `.stitch/SITE.md` file documenting the site vision and roadmap

**Optional:**
- Chrome DevTools MCP Server — enables visual verification of generated pages

## The Baton System

The `.stitch/next-prompt.md` file acts as a relay baton between iterations:

```markdown
---
page: about
---
A page describing how jules.top tracking works.

**DESIGN SYSTEM (REQUIRED):**
[Copy from .stitch/DESIGN.md Section 6]

**Page Structure:**
1. Header with navigation
2. Explanation of tracking methodology
3. Footer with links
```

**Critical rules:**
- The `page` field in YAML frontmatter determines the output filename
- The prompt content must include the design system block from `.stitch/DESIGN.md`
- You MUST update this file before completing your work to continue the loop

## Execution Protocol

### Step 1: Read the Baton

Parse `.stitch/next-prompt.md` to extract:
- **Page name** from the `page` frontmatter field
- **Prompt content** from the markdown body

### Step 2: Consult Context Files

Before generating, read these files:

| File | Purpose |
|------|---------|
| `.stitch/SITE.md` | Site vision, **Stitch Project ID**, existing pages (sitemap), roadmap |
| `.stitch/DESIGN.md` | Required visual style for Stitch prompts |

**Important checks:**
- Section 4 (Sitemap) — Do NOT recreate pages that already exist
- Section 5 (Roadmap) — Pick tasks from here if backlog exists
- Section 6 (Creative Freedom) — Ideas for new pages if roadmap is empty

### Step 3: Generate with Stitch

Use the Stitch MCP tools to generate the page:

1. **Discover namespace & version**: Run `list_tools` to find the Stitch MCP prefix and check whether the server exposes **V2** (`project_create`, `project_get`, `canvas_list`, `file_get`, `conversation_send_message`) or **V1** (`create_project`, `get_project`, `generate_screen_from_text`, `download_file`).
2. **Get or create project**:
   - If `.stitch/metadata.json` exists, use the `projectId` from it
   - Otherwise, call `[prefix]:project_create` (V1: `create_project`), then call `[prefix]:project_get` (V1: `get_project`) to retrieve full project details, and save them to `.stitch/metadata.json` (see schema below)
   - After generating each screen, refresh `.stitch/metadata.json` via `[prefix]:canvas_list` + `[prefix]:project_get` (V1: `[prefix]:get_project`) to update each screen's metadata (id, `sourceUri` / `sourceScreen`, dimensions, canvas position). V1 `get_project` may leave out a new screen until the project is opened in the Stitch web UI; in that case, use the ID that the generate call returned with `[prefix]:get_screen`.
3. **Generate screen**:
   - **V2 (`/mcp/v2`):** Call `[prefix]:conversation_send_message` with `projectId`, `text` (full prompt from the baton, specifying target device such as Desktop/Mobile), and optional `contextPaths: ["DESIGN.md"]` if `DESIGN.md` is saved in the project. On timeout, do **not** retry — call `conversation_list` + `conversation_list_messages` or `canvas_list`. If `conversation_send_message` or `canvas_list` rejects a legacy (non-`DESIGN_V2`) project, tell the user to open `https://stitch.withgoogle.com/projects/<projectId>` to upgrade it to Canvas, or create a new Canvas project.
   - **V1 (`/mcp/v1`):** Call `[prefix]:generate_screen_from_text` with `projectId`, `prompt`, and `deviceType` (`DESKTOP` or as specified). Save the screen ID that it returns. On timeout, do **not** retry: wait about 3 minutes and call `[prefix]:list_screens` once. If the new screen is missing, do not keep polling: give the user a direct link, `https://stitch.withgoogle.com/projects/<projectId>` with the real project ID filled in, and ask them to open it and let it load. Then call `list_screens` again.
4. **Retrieve assets**: Before downloading, check if `.stitch/designs/{page}.html` and `.stitch/designs/{page}.png` already exist:
   - **If files exist**: Ask the user whether to refresh the designs from the Stitch project or reuse the existing local files. Only re-download if the user confirms.
   - **If files do not exist**:
     - **V2 (`/mcp/v2`):** Call `[prefix]:canvas_list` (`projectId`) to get the newly generated node's `sourceUri`, then call `[prefix]:file_get` (`projectId`, `paths: [sourceUri]`) and write the returned `content` to `.stitch/designs/{page}.html`.
     - **V1 (`/mcp/v1`):** Use `[prefix]:download_file` (do **not** fetch `downloadUrl` directly with `curl`/`web_fetch` or append `=w{width}`): `htmlCode.name` → `.stitch/designs/{page}.html`, and if `screenshot.name` is present, base64-decode `image` → `.stitch/designs/{page}.png`.

### Step 4: Integrate into Site

1. Move generated HTML from `.stitch/designs/{page}.html` to `site/public/{page}.html`
2. Fix any asset paths to be relative to the public folder
3. Update navigation:
   - Find existing placeholder links (e.g., `href="#"`) and wire them to the new page
   - Add the new page to the global navigation if appropriate
4. Ensure consistent headers/footers across all pages

### Step 4.5: Visual Verification (Optional)

If the **Chrome DevTools MCP Server** is available, verify the generated page:

1. **Check availability**: Run `list_tools` to see if `chrome*` tools are present
2. **Start dev server**: Use Bash to start a local server (e.g., `npx serve site/public`)
3. **Navigate to page**: Call `[chrome_prefix]:navigate` to open `http://localhost:3000/{page}.html`
4. **Capture screenshot**: Call `[chrome_prefix]:screenshot` to capture the rendered page
5. **Visual comparison**: Compare against the Stitch screenshot (`.stitch/designs/{page}.png`) for fidelity
6. **Stop server**: Terminate the dev server process

> **Note:** This step is optional. If Chrome DevTools MCP is not installed, skip to Step 5.

### Step 5: Update Site Documentation

Modify `.stitch/SITE.md`:
- Add the new page to Section 4 (Sitemap) with `[x]`
- Remove any idea you consumed from Section 6 (Creative Freedom)
- Update Section 5 (Roadmap) if you completed a backlog item

### Step 6: Prepare the Next Baton (Critical)

**You MUST update `.stitch/next-prompt.md` before completing.** This keeps the loop alive.

1. **Decide the next page**: 
   - Check `.stitch/SITE.md` Section 5 (Roadmap) for pending items
   - If empty, pick from Section 6 (Creative Freedom)
   - Or invent something new that fits the site vision
2. **Prepare the prompt body.** Give `enhance-prompt` the selected page idea and the design system from Section 6 of `.stitch/DESIGN.md`.
   Ask for the enhanced prompt as text, with a one-line page description and a numbered page structure.
   If `enhance-prompt` is unavailable, draft those parts directly.
3. **Write `.stitch/next-prompt.md`.** Put the selected page slug in the YAML `page` field.
   Between the description and the page structure, include exactly one design system block copied from Section 6.

> Continued in references/overflow.md.
