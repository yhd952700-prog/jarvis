---
name: stitch-generate-design
description: "Generate new screens from text prompts or images, edit existing screens with prompts and design system tokens, and generate design variants using Stitch MCP. Includes prompt enhancement pipeline, design mappings, professional UI/UX terminology, design tokens and theme system capabilities."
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
  upstream_path: plugins/stitch-design/skills/generate-design/SKILL.md
  extraction: 'SKILL.md + references/*.md only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

> **Jarvis gate:** New creative assets only; Jarvis workbench定版 shape and mascot locked, account/upload/publish/spend Hughes-approved, no credentials in docs.

# Generate Design

Create new design screens from text descriptions, images, or mockups, edit
existing screens with prompts and design system tokens, and generate design
variants using Stitch MCP.

> [!NOTE]
> Refer to your system prompt for instruction on handling MCP tool prefixes for
> all tools mentioned in this skill.
>
> **Stitch MCP Version (V2 & V1):** Check your available Stitch
> MCP tools:
> - **V2 (`/mcp/v2`):** Use `project_list`, `project_create`,
>   `canvas_list`, `file_get`, and **`conversation_send_message`** (for ALL
>   agent requests: generating new screens, editing screens, generating variants,
>   and design-system updates). On timeout, do **not** retry — call
>   `conversation_list` + `conversation_list_messages` or `canvas_list`.
> - **V1 (`/mcp/v1`):** If your server exposes `list_projects` /
>   `generate_screen_from_text` instead of `project_list` /
>   `conversation_send_message`, use the V1 calls noted in each step. On timeout,
>   do **not** retry — follow
>   [Recover Screens After a Timeout (V1)](#recover-screens-after-a-timeout-v1).
> - **Legacy V1 projects on `/mcp/v2`:** If `canvas_*`, `file_*`, or
>   `conversation_*` rejects a project because it is a legacy (non-`DESIGN_V2`)
>   project, tell the user to open
>   `https://stitch.withgoogle.com/projects/<projectId>` to upgrade it to Canvas,
>   or switch to/create a Canvas project.

## 🎨 Prompt Enhancement Pipeline

Before calling any Stitch generation or editing tool, you MUST enhance the
user's prompt.

### 1. Analyze Context

- **Project**: Use `project_list` (V1: `list_projects`) to find the correct
  `projectId`. If no suitable project exists, create one using `project_create`
  (V1: `create_project`).
- **Design System**:
  - **V2**: Call `canvas_list` (or `file_list`) to check if `DESIGN.md` / a
    `DESIGN_SYSTEM` node already exists in the project. If so, reference it via
    `contextPaths: ["DESIGN.md"]` or its node ID in `canvasNodeIds` and do
    NOT duplicate hex codes or font names in the generation prompt.
  - **V1**: Check via `list_design_systems`. If one exists, pass its `assetId`
    as `designSystem`. If none exists, delegate to the **manage-design-system**
    skill first before generating screens.

### 2. Refine UI/UX Terminology

Consult [Design Mappings](references/design-mappings.md) to replace vague terms.

- Vague: "Make a nice header"
- Professional: "Sticky navigation bar with glassmorphism effect and centered
  logo"

Use [Prompting Keywords](references/prompt-keywords.md) for component names,
adjective palettes, color roles, and shape descriptions.

### 3. Structure the Final Prompt

Format the enhanced prompt for Stitch. Focus exclusively on **layout, content,
and structure** — never include colors, fonts, or theme instructions (these are
handled by the manage-design-system skill at the project level).

For **new screens**, use this template:

```markdown
[Overall purpose and user intent of the page]

**PLATFORM:** [Web/Mobile], [Desktop/Mobile]-first

**PAGE STRUCTURE:**
1. **Header:** [Description of navigation and branding]
2. **Hero Section:** [Headline, subtext, and primary CTA]
3. **Primary Content Area:** [Detailed component breakdown]
4. **Footer:** [Links and copyright information]
```

For **edits**, be specific about what to change:

- **Location**: "Change the [primary button] in the [hero section]..."
- **Visuals**: "...to a darker blue (#004080) and add a subtle shadow."
- **Structure**: "Add a secondary button next to the primary one with the text
  'Learn More'."

> [!CAUTION]
> Do NOT include hex codes, font names, color palettes, roundness values, or
> any design system tokens in a **generation** prompt. These are applied at the
> project level by the manage-design-system skill and will conflict if
> duplicated. (For **edit** prompts, hex codes are acceptable for precise
> color adjustments.)

### 4. Present AI Insights

After any tool call, always surface the `outputComponents` (Text Description and
Suggestions) to the user.

See [examples/enhanced-prompt.md](examples/enhanced-prompt.md) for a full
before/after prompt enhancement example.

--------------------------------------------------------------------------------

## Steps

### Determine the Mode

Decide which flow to use based on the user's request:

- User wants to create from a text description → **Generate from Text** flow
- User provides an image, screenshot, or mockup → **Generate from Image** flow
- User wants to modify an existing screen → **Edit** flow
- User wants layout/color/content variations → **Generate Variants** flow

---

### Generate from Text Flow (New Screen)

#### 1. Enhance the User Prompt

Apply the Prompt Enhancement Pipeline above.

#### 2. Identify the Project

Use `project_list` (V1: `list_projects`) to find the correct `projectId` if it
is not already known.

#### 3. Generate the Screen

- **V2 (`/mcp/v2`):** Call `conversation_send_message` with the enhanced prompt
  (include target device form factor such as Desktop/Mobile in `text`, and pass
  `contextPaths: ["DESIGN.md"]` if the project has a `DESIGN.md` file):

```json
{
  "projectId": "...",
  "text": "[Your Enhanced Prompt]",
  "contextPaths": ["DESIGN.md"]
}
```

- **V1 (`/mcp/v1`):** Call `generate_screen_from_text` with the enhanced prompt and
  the `designSystem` ID (if found in Step 1):

```json
{
  "projectId": "...",
  "prompt": "[Your Enhanced Prompt]",
  "designSystem": "assets/...",
  "deviceType": "DESKTOP"
}
```

  Keep the new screen's ID from `outputComponents` (`design.screens[].name`) and
  use it for every later step: the screen may not be in `list_screens` yet.

#### 4. Present AI Feedback

Surface `responseText` (V2) or the text description and suggestions from
`outputComponents` (V1) to the user.

#### 5. Download Design Assets

Save the generated screen assets to `.stitch/designs`:

- **V2 (`/mcp/v2`):** Call `canvas_list` (`projectId`) to discover the newly
  created `SCREEN` node(s) and their `sourceUri` paths (e.g.,
  `screens/home/index.html`), then call `file_get` (`projectId`,
  `paths: [...]`) in a single batch and write each entry's `content` to
  `.stitch/designs/<slug>.html`.
- **V1 (`/mcp/v1`):** Use **`download_file`** with `name` set to `htmlCode.name`
  (`projects/{projectId}/files/{fileId}`) → `.stitch/designs/<slug>.html`, and
  if `screenshot.name` is present, call `download_file` and base64-decode
  `image` → `.stitch/designs/<slug>.png`.
- **Do NOT** fetch `downloadUrl` directly with `curl` or `web_fetch` — those
  URLs require credentials and return a JSON wrapper rather than the raw file.
- **Directory**: Ensure `.stitch/designs` exists.

#### 6. Review and Refine

- If the result is not exactly as expected, continue with the **Edit** flow
  to make targeted adjustments.
- Do NOT re-generate from scratch unless the fundamental layout is wrong.

---

### Generate from Image Flow (Image/Mockup → Design)

Use this flow when the user provides an image, screenshot, or design mockup to
recreate in Stitch.

#### 1. Identify the Project

Use `project_list` (V1: `list_projects`) to find the correct `projectId`. If no
suitable project exists, create one using `project_create` (V1:
`create_project`).

#### 2. Upload the Image

Delegate to the **upload-to-stitch** skill to upload the image to the project.

#### 3. Refine with Edit

- **V2 (`/mcp/v2`):** Call `canvas_list` to find the uploaded image's canvas node
  ID (or its project file path), then call `conversation_send_message` with
  `canvasNodeIds: ["<uploaded-node-id>"]` and a descriptive prompt:

> Continued in references/overflow.md.
