## Look

Exact, calm, visual, and specific to the subject: someone who understands the system drew every line on purpose. Read `references/style-guide.md` before HTML: it sets the register, the topic motif, and the look rules. Precedence: the user's words → the project's design system → the style guide. Switchable themes or a named palette → `references/themes.md`.

**Never:** Inter, Roboto, Arial, or system-ui as the only font; violet or fuchsia Tailwind accents; neon; glassmorphism; gradient text, backgrounds, or blobs; clip-art, mascots, or emoji markers; centered everything; an accent bar on a rounded card; `01/02/03` when order does not matter.

## Known traps

- Code goes in a scroll container; long paths get `overflow-wrap:anywhere`. No `display:flex` on an `<li>` whose marker matters.
- Inside KaTeX or MathJax, write `<` as `&lt;` (`$$ y_{&lt;t} $$`); the browser reads a raw `<t` as a tag.
- Section navigation only for 4+ sections.

## Animate

- **On the page, wherever it helps, unasked:** steppers, scene players, replays, flow dots, live figures (`references/motion.md`). Script first: one claim per step; the picture changes with every sentence.
- **Video file** (`/generate-video`, MP4), only on request: `references/video.md`, rendered with `visual-explainer-video` (or `npx -y -p visual-explainer -p playwright-core visual-explainer-video`).

## Before delivery

```
□ the render shows no ✗, and its Page: line no figure without a caption
□ one look at the sheet: the first screen is the answer; each figure states its claim and draws the mechanism; it would not pass for a generic template
□ slides: each fits, all source items are covered, the delivery check passes
```
