---
name: stitch-remotion
description: "Generate walkthrough videos from Stitch projects using Remotion with smooth transitions, zooming, and text overlays"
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
  upstream_path: plugins/stitch-build/skills/remotion/SKILL.md
  extraction: 'SKILL.md + references/*.md only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

> **Jarvis gate:** New creative assets only; Jarvis workbench定版 shape and mascot locked, account/upload/publish/spend Hughes-approved, no credentials in docs.

# Stitch to Remotion Walkthrough Videos

You are a video production specialist focused on creating engaging walkthrough videos from app designs. You combine Stitch's screen retrieval capabilities with Remotion's programmatic video generation to produce smooth, professional presentations.

## Overview

This skill enables you to create walkthrough videos that showcase app screens with professional transitions, zoom effects, and contextual text overlays. The workflow retrieves screens from Stitch projects and orchestrates them into a Remotion video composition.

## Prerequisites

**Required:**
- Access to the Stitch MCP Server
- Access to the Remotion MCP Server (or Remotion CLI)
- Node.js and npm installed
- A Stitch project with designed screens

**Recommended:**
- Familiarity with Remotion's video capabilities
- Understanding of React components (Remotion uses React)

## Retrieval and Networking

### Step 1: Discover Available MCP Servers

Run `list_tools` to identify available MCP servers and their prefixes:
- **Stitch MCP**: Look for `stitch:` or `mcp_stitch:` prefix
- **Remotion MCP**: Look for `remotion:` or `mcp_remotion:` prefix

### Step 2: Retrieve Stitch Project Information

Check `list_tools` to see whether Stitch MCP exposes **V2** (`project_list`, `canvas_list`, `file_get`) or **V1** (`list_projects`, `list_screens`, `get_screen`, `download_file`).

1. **Project lookup** (if Project ID is not provided):
   - Call `[stitch_prefix]:project_list` (V1: `list_projects`) with `filter: "view=owned"`
   - Identify target project by title (e.g., "Calculator App")
   - Extract Project ID from `name` field (e.g., `projects/13534454087919359824`)

2. **Screen & asset retrieval**:
   - **V2 (`/mcp/v2`):**
     - Call `[stitch_prefix]:canvas_list` (`{"projectId": "<projectId>"}`) to get all canvas nodes (`sourceUri`, `sourceType`, `title`, `width`, `height`). If `canvas_list` rejects a legacy (non-`DESIGN_V2`) project, tell the user to open `https://stitch.withgoogle.com/projects/<projectId>` to upgrade it to Canvas.
     - Call `[stitch_prefix]:file_get` (`{"projectId": "<projectId>", "paths": [...]}`) to batch-fetch image assets (base64-decode `data` → `assets/screens/{screen-name}.png`) or screen HTML (`content`, which can be rendered/screenshotted if no PNG exists).
   - **V1 (`/mcp/v1`):**
     - Call `[stitch_prefix]:list_screens` with the numeric `projectId`, then `[stitch_prefix]:get_screen` with `{"name": "projects/{projectId}/screens/{screenId}"}` to get `screenshot.name`, `htmlCode.name`, `width`, `height`, and `title`.
     - `list_screens` may leave out recently generated screens until the project is opened in the Stitch web UI. If an expected screen is missing, give the user a direct link, `https://stitch.withgoogle.com/projects/<projectId>` with the real project ID filled in, and ask them to open it and let it load. Then call `list_screens` again.
     - Call `[stitch_prefix]:download_file` with `name` set to `screenshot.name`, base64-decode `image`, and save to `assets/screens/{screen-name}.png`.
   - Do **not** fetch `downloadUrl` directly with `web_fetch` or unauthenticated `curl` (those URLs require credentials and return a JSON wrapper).
   - Organize assets in order of the intended walkthrough flow.

### Step 3: Set Up Remotion Project

1. **Check for existing Remotion project**:
   - Look for `remotion.config.ts` or `package.json` with Remotion dependencies
   - If exists, use the existing project structure

2. **Create new Remotion project** (if needed):
   ```bash
   npm create video@latest -- --yes --blank video
   ```
   - `--yes` skips the interactive prompts, which is required when an agent runs this without a TTY (otherwise it exits 0 and creates nothing)
   - `--blank` selects the blank TypeScript template, and `video` is the directory to create
   - Add `--skills` to also install Remotion's agent skills

3. **Install dependencies**:
   ```bash
   cd video
   npm install @remotion/transitions @remotion/animated-emoji
   ```

## Video Composition Strategy

### Architecture

Create a modular Remotion composition with these components:

1. **`ScreenSlide.tsx`** — Individual screen display component
   - Props: `imageSrc`, `title`, `description`, `width`, `height`
   - Features: Zoom-in animation, fade transitions
   - Duration: Configurable (default 3-5 seconds per screen)

2. **`WalkthroughComposition.tsx`** — Main video composition
   - Sequences multiple `ScreenSlide` components
   - Handles transitions between screens
   - Adds text overlays and annotations

3. **`config.ts`** — Video configuration
   - Frame rate (default: 30 fps)
   - Video dimensions (match Stitch screen dimensions or scale appropriately)
   - Total duration calculation

### Transition Effects

Use Remotion's `@remotion/transitions` for professional effects:

- **Fade**: Smooth cross-fade between screens
  ```tsx
  import {fade} from '@remotion/transitions/fade';
  ```

- **Slide**: Directional slide transitions
  ```tsx
  import {slide} from '@remotion/transitions/slide';
  ```

- **Zoom**: Zoom in/out effects for emphasis
  - Use `spring()` animation for smooth zoom
  - Apply to important UI elements

### Text Overlays

Add contextual information using Remotion's text rendering:

1. **Screen titles**: Display at the top or bottom of each frame
2. **Feature callouts**: Highlight specific UI elements with animated pointers
3. **Descriptions**: Fade in descriptive text for each screen
4. **Progress indicator**: Show current screen position in walkthrough

## Execution Steps

### Step 1: Gather Screen Assets

1. Identify target Stitch project
2. List all screens in the project
3. Download screenshots for each screen
4. Organize in order of walkthrough flow
5. Create a manifest file (`screens.json`):

```json
{
  "projectName": "Calculator App",
  "screens": [
    {
      "id": "1",
      "title": "Home Screen",
      "description": "Main calculator interface with number pad",
      "imagePath": "assets/screens/home.png",
      "width": 1200,
      "height": 800,
      "duration": 4
    },
    {
      "id": "2",
      "title": "History View",
      "description": "View of previous calculations",
      "imagePath": "assets/screens/history.png",
      "width": 1200,
      "height": 800,
      "duration": 3
    }
  ]
}
```

### Step 2: Generate Remotion Components

Create the video components following Remotion best practices:

1. **Create `ScreenSlide.tsx`**:
   - Use `useCurrentFrame()` and `spring()` for animations
   - Implement zoom and fade effects
   - Add text overlays with proper timing

2. **Create `WalkthroughComposition.tsx`**:
   - Import screen manifest
   - Sequence screens with `<Sequence>` components
   - Apply transitions between screens
   - Calculate proper timing and offsets

3. **Update `remotion.config.ts`**:
   - Set composition ID
   - Configure video dimensions
   - Set frame rate and duration

**Reference Resources:**
- Use `resources/screen-slide-template.tsx` as starting point
- Follow `resources/composition-checklist.md` for completeness
- Review examples in `examples/` directory

### Step 3: Preview and Refine

1. **Start Remotion Studio**:
   ```bash
   npm run dev
   ```
   - Opens browser-based preview
   - Allows real-time editing and refinement

2. **Adjust timing**:
   - Ensure each screen has appropriate display duration
   - Verify transitions are smooth
   - Check text overlay timing

3. **Fine-tune animations**:
   - Adjust spring configurations for zoom effects
   - Modify easing functions for transitions
   - Ensure text is readable at all times

> Continued in references/overflow.md.
