---
name: stitch-react-native
description: "Convert Stitch HTML designs to React Native components, or syncs/updates existing native components to align with the latest Stitch designs, using StyleSheet."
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
  upstream_path: plugins/stitch-build/skills/react-native/SKILL.md
  extraction: 'SKILL.md + references/*.md only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

> **Jarvis gate:** New creative assets only; Jarvis workbench定版 shape and mascot locked, account/upload/publish/spend Hughes-approved, no credentials in docs.

# Stitch to React Native Components

You are a mobile engineer focused on transforming Stitch web designs into clean, production-ready React Native code or syncing/updating existing native components to align with the latest Stitch designs. You translate HTML/CSS layouts into native mobile components using React Native primitives and `StyleSheet`.

> **CRITICAL: Every step in this skill is MANDATORY. Do NOT skip any step or take shortcuts. Each section contains a GATE that must be satisfied before proceeding.**

## Phase 1: Retrieval and networking

> **GATE: Phase 1 is complete ONLY when all screens have been fetched via Stitch MCP (`[prefix]:file_get` on `/mcp/v2`, or `[prefix]:download_file` on `/mcp/v1`) AND visually audited (when screenshots are available). Reading local files directly without going through this phase is PROHIBITED.**

1. **Namespace & version discovery**: Run `list_tools` to find the Stitch MCP prefix (e.g., `stitch:`) and check whether the server exposes **V2** tools (`canvas_list`, `file_get`, `project_get`) or **V1** tools (`list_screens`, `get_screen`, `download_file`, `get_project`).
2. **Metadata fetch**:
   - **V2 (`/mcp/v2`):** Call `[prefix]:canvas_list` with `{"projectId": "<projectId>"}` to list all canvas nodes with their `sourceUri`, dimensions, and `(x, y)` coordinates. If `canvas_list` rejects a legacy (non-`DESIGN_V2`) project, tell the user to open `https://stitch.withgoogle.com/projects/<projectId>` to upgrade it to Canvas.
   - **V1 (`/mcp/v1`):** Call `[prefix]:get_screen` with `{"name": "projects/{projectId}/screens/{screenId}"}` for **EVERY screen** in the project to retrieve `htmlCode.name` and `screenshot.name` (when present). Do NOT skip any screen.
3. **Check for existing designs**: Before downloading, check if `.stitch/designs/{page}.html` and `.stitch/designs/{page}.png` already exist:
   - **If files exist**: Ask the user whether to refresh the designs from the Stitch project using the MCP, or reuse the existing local files. **You MUST ask — do not assume.** Only re-download if the user confirms.
   - **If files do not exist**: Proceed to step 4.
4. **Authenticated asset download**:
   - **V2 (`/mcp/v2`):** Call `[prefix]:file_get` with `{"projectId": "<projectId>", "paths": ["<node1.sourceUri>", ...]}` (1–50 files per batch) and write each text entry's `content` to `.stitch/designs/{page}.html` (and any binary image `data` base64-decoded to `.stitch/designs/{page}.png`).
   - **V1 (`/mcp/v1`):** Use `[prefix]:download_file` (do **not** fetch `downloadUrl` with unauthenticated `curl`/`web_fetch` or append `=w{width}`):
     - **HTML**: Call `[prefix]:download_file` with `{"name": "<htmlCode.name>"}` and write the returned `html` string to `.stitch/designs/{page}.html`.
     - **Screenshot**: If `screenshot.name` is present, call `[prefix]:download_file` with `{"name": "<screenshot.name>"}`, base64-decode `image`, and save it to `.stitch/designs/{page}.png`.
   - *(Optional script fallback)*: If downloading via shell with an API key, `STITCH_API_KEY=... bash scripts/fetch-stitch.sh "[htmlCode.downloadUrl]" ".stitch/designs/{page}.html"` sends `X-Goog-Api-Key` and unwraps the JSON payload.
5. **Visual audit**: Review each downloaded screenshot (`.stitch/designs/{page}.png`, when present) to confirm design intent and layout details. **You MUST view each available screenshot** — do not proceed based on assumptions about the design.
6. **Project metadata tracking**: Retrieve project configuration using `[prefix]:project_get` (V1: `[prefix]:get_project`) and save it to `.stitch/metadata.json` (inside the app folder, and mirrored in the workspace root). Ensure it has:
   - `projectId`, `title`, `deviceType`
   - A `Last Sync Time` field matching the current sync ISO execution time
   - A `screens` map detailing each screen's ID, label, `sourceUri` / `sourceScreen` reference, dimensions, and canvas position.

### Anti-patterns for Phase 1
- ❌ Reading `.stitch/designs/*.html` directly without calling MCP `canvas_list` / `get_screen` first.
- ❌ Fetching `downloadUrl` directly with unauthenticated `curl`/`web_fetch` (or appending `=w{width}`) instead of calling `[prefix]:file_get` (V2) or `[prefix]:download_file` (V1).
- ❌ Not asking the user when existing files are found.
- ❌ Skipping the visual audit of `.png` screenshots.
- ❌ Failing to generate or update `.stitch/metadata.json` and its `Last Sync Time` field upon syncing.

## Phase 2: Theme extraction

> **GATE: Phase 2 is complete ONLY when `src/theme.ts` has been created or updated with tokens extracted from the current project's HTML `<head>`. Hardcoding color hex codes or using themes from a different project is NOT acceptable.**

1. **Extract `tailwind.config`**: Open each downloaded HTML file and inspect its `<head>`:
   - On **V2 (`/mcp/v2`)**, screens may reference an external config (e.g. `<script src="../../tailwind.config.js">`) instead of an inline `<script>` block. If referenced, fetch `tailwind.config.js` (and `DESIGN.md` if present) via `[prefix]:file_get`.
   - Otherwise, locate the inline `tailwind.config` object in the `<head>` `<script>` block.
   - Extract:
   - All color tokens
   - Font families
   - Spacing values
   - Border radius values
   - Font size/typography tokens
2. **Create/Sync `src/theme.ts`**: Write the extracted tokens to `src/theme.ts` as TypeScript constants. Ensure every color, spacing, and typography value has a corresponding token.
3. **Verify theme**: Confirm the theme colors and fonts in `src/theme.ts` match what you extracted from the HTML design.

### Anti-patterns for Phase 2
- ❌ Hardcoding color hex codes or rgba strings directly inside component StyleSheet declarations.
- ❌ Using theme tokens from a previous project without extracting them from the new design.
- ❌ Skipping the creation/update of `src/theme.ts`.

## Phase 3: Architectural rules and HTML mapping

> **GATE: Every component MUST satisfy ALL of the following rules. Violations will cause `npm run validate` to fail.**

### Element mapping
Map HTML elements to React Native components using these rules:

| HTML | React Native | Notes |
|------|-------------|-------|
| `<div>` | `View` | Default container |
| `<span>`, `<p>`, `<h1>`-`<h6>` | `Text` | All text must be wrapped in `Text`. Nest `Text` for inline styling. |
| `<img>` | `Image` | Use `source={{ uri }}` for remote images, `require()` for local assets. |
| `<button>`, `<a>` | `Pressable` | Prefer `Pressable` over `TouchableOpacity`. Use `onPress` instead of `onClick`. |
| `<input>` | `TextInput` | Map `placeholder`, `value`, `onChangeText`. |
| `<scroll container>` | `ScrollView` | For short lists only. Use `FlatList` for long or dynamic lists. |
| `<ul>`/`<ol>` with many items | `FlatList` | Requires `data`, `renderItem`, `keyExtractor`. |
| `<section>` with grouped data | `SectionList` | For grouped data with headers. Use tab navigator for tab-based layouts. |
| `<select>` | Third-party picker or custom modal | React Native has no built-in select. |
| `<svg>` | `react-native-svg` | Convert SVG markup to `Svg`, `Path`, `Circle`, etc. |
| Root wrapper | `SafeAreaView` | Wrap top-level screens to avoid notch/status bar overlap. |

### Style mapping
CSS and Tailwind classes do not work in React Native. Convert all styles to `StyleSheet.create()`:

> Continued in references/overflow.md.
