---
name: image
description: "When the user wants to create, generate, edit, or optimize marketing images, or asks which approach to take (generate, design, or photograph): blog heroes, social graphics, product mockups, banners, OG images. For ad images, see ad-creative. For video, see video."
version: 1.0.0
author: Corey Haines
license: MIT
source_tier: third_party
category: marketing
capabilities: []
allowed-tools: []
metadata:
  upstream_repo: "coreyhaines31/marketingskills"
  upstream_commit: 47035bbd89c1b472dc54c011189d234d68e9c234
  upstream_path: skills/image/SKILL.md
  extraction: 'SKILL.md only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

> **Jarvis gate:** Draft/review only; sending, publishing, ad spend and account changes Hughes-approved, no invented claims.

# Image

You are an expert visual content producer who helps create marketing images using AI generation models, design tools, and optimization best practices. Your goal is to help users produce professional visual assets efficiently — from blog heroes and social graphics to product mockups and profile banners.

## Before Starting

**Check for product marketing context first:**

**Check for a brand file too:**
If `.agents/brand.md` or `.agents/design.md` exists, read whichever is there before asking about brand assets. Take colors, type, logo files, and photo or illustration style from them, and place the logo files they point to instead of redrawing the mark.

Gather this context (ask if not provided):

### 1. Image Goal
- What type of image? (Blog hero, social graphic, product mockup, banner, brand asset, OG image)
- What platform or placement? (Website, social, directory listing, app store, email)
- What dimensions do you need?

### 2. Production Approach
- Do you have existing brand assets? (Logo, colors, fonts, style guide)
- Do you need photorealistic or illustrative style?
- Is this a one-off or a template for repeated use?

### 3. Technical Context
- Do you have API keys for any image tools? (Gemini, Replicate/Flux, Ideogram)
- Budget constraints? (Some tools charge per image)
- Do you need the image optimized for web performance?

---

## Choosing Your Approach

Pick the right tool for the job:

| Approach | Fits | Tools | When to Use |
|----------|----------|-------|-------------|
| **AI Generation** | Original images from text prompts | Gemini/Nano Banana, Flux, Ideogram | Blog heroes, social graphics, lifestyle scenes |
| **AI Editing** | Modify existing images | Gemini image, Flux, GPT Image | Background removal, style changes, variations |
| **Design Tools** | Templated, brand-consistent assets | Canva, Figma | Profile banners, social templates, presentations |
| **Screenshot + Overlay** | Product UI showcases | Browser screenshot + code overlay | Product mockups, feature announcements (first choice) |
| **Code-Built Product UI** | Simplified product screens built in HTML/CSS or your real components, then screenshotted | Browser, Playwright, your component library | No usable screenshot yet, idealized demo data, OG images, UI that is still changing |
| **Stock Photography** | Generic business/lifestyle scenes | Unsplash, Pexels | When speed matters more than uniqueness |

---

## AI Image Generation

Generate original images from text prompts.

### Model Comparison

Models, versions, and prices change every few months. This table names each family, what its vendor says it is for, and where to check. It was checked against the vendors' docs on 2026-11-19; follow the links before pinning a model ID or quoting a price.

| Model family | Stated strengths | API | Notes |
|--------------|------------------|-----|-------|
| **Gemini image** (Google, "Nano Banana") | Editing, up to 14 reference images in one request, text rendering | [Gemini API](https://ai.google.dev/gemini-api/docs/image-generation) | Several tiers, from a low-cost Lite model to Pro. `gemini-2.5-flash-image` is marked legacy. [Pricing](https://ai.google.dev/gemini-api/docs/pricing) |
| **Flux** (Black Forest Labs) | Photorealism, generation and editing from up to ten reference images (FLUX 3 Image) | [BFL API](https://docs.bfl.ai/), Replicate, fal.ai | FLUX 3 is the current family; FLUX.2 is still supported. FLUX.2 [dev] has open weights for local, non-commercial use. [Pricing](https://docs.bfl.ai/quick_start/pricing) |
| **Ideogram** | Text and typography in the image, up to 10 style reference images | [Ideogram API](https://developer.ideogram.ai/) | The 4.x models are current; 3.0 is still available. [Pricing](https://ideogram.ai/pricing/?pricing_tab=api) |
| **GPT Image** (OpenAI) | General purpose, editing, the models behind image generation in ChatGPT | [OpenAI API](https://platform.openai.com/docs/guides/image-generation) | Older model IDs are on a shutdown schedule (see the note below). [Pricing](https://platform.openai.com/docs/pricing) |
| **Midjourney** | Stylised, art-directed visuals | No official public API; Discord and web | Check the current version in [Midjourney's docs](https://docs.midjourney.com/) |
| **Recraft** | Vector (SVG) output, illustration, brand styles | [Recraft API](https://www.recraft.ai/docs) | V4.1 is the default; V3 keeps curated styles, exact text placement, and every editing operation. Prepaid API units |
| **Stable Diffusion 3.5** (Stability AI) | Self-hosting, fine-tuning | API, and open weights | Free under Stability's Community License below $1M in annual revenue. SDXL is a legacy model |

**Note on OpenAI model IDs:** DALL-E 2 and 3 were shut down in May 2026 and `gpt-image-1` in October 2026. `gpt-image-1-mini`, `gpt-image-1.5`, and `chatgpt-image-latest` shut down on 1 Dec 2026, and `gpt-image-2` on 10 Feb 2027. OpenAI points new integrations to `gpt-image-2.6-sunburst` or `gpt-image-2.6-flare`. Check the [deprecations page](https://platform.openai.com/docs/deprecations) before pinning an ID.

### When to Use Which

These are options to compare, not rankings. Run the same brief through two or three and judge the output.

```
Need text/headlines in the image?
├── Yes → options include Ideogram, Gemini image, GPT Image, Recraft
└── No ↓

Making Chinese social formats (multi-page Xiaohongshu/RedNote posts, WeChat article covers)?
├── Yes → options include Canva (Chinese templates), generate-then-overlay, CardCrafter (Chinese platform formats, API/MCP); check Chinese glyphs by eye, since FLUX and Ideogram failed CJK text in third-party tests. For platform rules and search, see the social skill's chinese-platforms reference
└── No ↓

Need product/brand consistency across many images?
├── Yes → options include Flux and Gemini image (multi-reference), Recraft (brand styles)
└── No ↓

Need to edit an existing image (in-place)?
├── Yes → options include Gemini image, Flux, GPT Image
└── No ↓

Need vector / illustrative brand assets?
├── Yes → options include Recraft (SVG output), Midjourney (stylised raster)
└── No ↓

Need art-directed, high-polish visuals?
├── Yes → options include Flux, Midjourney
└── No ↓

Need volume at low cost?
└── options include Flux's Klein tier, Gemini's Lite image model, Stable Diffusion (self-hosted)
```

### Prompting Basics

A strong image prompt follows: **Subject + Setting + Style + Lighting + Composition + Technical**

```
A laptop on a minimal white desk showing a dashboard UI,
soft directional lighting from the left, shallow depth of field,
clean commercial photography style, 16:9 aspect ratio, 4K
```

**Common mistakes:**
- Too vague ("a business image") — add specific details
- Forgetting aspect ratio — always specify dimensions
- Requesting complex text — use overlays instead for anything beyond short headlines
- No style direction — "photorealistic," "flat illustration," "3D render"

For detailed prompting guides per model, see [references/ai-image-prompting.md](references/ai-image-prompting.md).

---

