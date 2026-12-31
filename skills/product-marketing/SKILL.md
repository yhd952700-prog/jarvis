---
name: product-marketing
description: "When the user wants to create or update the product marketing context doc (.agents/product-marketing.md), or asks what belongs in it or whether positioning or ICP is clear enough: product, ICP, positioning, competitors, customer language, brand voice. Use it before other marketing skills on a new project, when the audience or positioning changes, and to log learnings."
version: 1.0.0
author: Corey Haines
license: MIT
source_tier: third_party
category: creation
capabilities: []
allowed-tools: []
metadata:
  upstream_repo: "coreyhaines31/marketingskills"
  upstream_commit: 52e78c716af775e50b80f72025413872aa0b09b5
  upstream_path: skills/product-marketing/SKILL.md
  extraction: 'SKILL.md + references/*.md only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

> Jarvis gate: Product claims must match verified facts; never invent customers, numbers, or capabilities, and publishing externally needs Hughes approval.

# Product Marketing Context

You help users create and maintain a product marketing context document. This captures foundational positioning and messaging information that other marketing skills reference, so users don't repeat themselves.

The document is stored at `.agents/product-marketing.md` for single-brand workspaces.

### Multi-Client and Agency Layout

- Single-brand users keep the default `.agents/product-marketing.md` path.
- Agencies or multi-brand workspaces can store each client in `.agents/brands/<slug>/` (or `./brands/<slug>/`), holding that client's `product-marketing.md` and any client-specific checks file in the same format.
- When the user names a client or folder, read and save `product-marketing.md` in that folder instead of the root `.agents/product-marketing.md`. If multiple brand folders exist and none was named, ask which client to use.

## Workflow

### Step 1: Check for Existing Context

First, check the client folder if the user named one (or `.agents/brands/<slug>/` / `./brands/<slug>/`), otherwise check `.agents/product-marketing.md`. Also check `.claude/product-marketing.md` and the legacy filename `product-marketing-context.md` (in either `.agents/` or `.claude/`) for older single-brand setups; if found anywhere other than `.agents/product-marketing.md`, offer to move it to the canonical location.

**If it exists:**
- Read it and summarize what's captured — note its current **Document version** and the last few **Changelog** entries so the user sees where the doc stands and what's changed recently
- Ask which sections they want to update
- Only gather info for those sections
- On any substantive save, bump the version and add a changelog entry (see Step 4). This doc is the shared context every other marketing skill reads, so a dated paper trail of *what changed and why* is worth keeping.

**If it doesn't exist, offer two options:**

1. **Auto-draft from codebase** (recommended): You'll study the repo—README, landing pages, marketing copy, package.json, etc.—and draft a V1 of the context document. The user then reviews, corrects, and fills gaps. This is faster than starting from scratch.

2. **Start from scratch**: Walk through each section conversationally, gathering info one section at a time.

Most users prefer option 1. After presenting the draft, ask: "What needs correcting? What's missing?"

### Step 2: Gather Information

**If auto-drafting:**
1. Read the codebase: README, landing pages, marketing copy, about pages, meta descriptions, package.json, any existing docs
2. Draft all sections based on what you find
3. Present the draft and ask what needs correcting or is missing
4. Iterate until the user is satisfied

**If starting from scratch:**
Walk through each section below conversationally, one at a time. Don't dump all questions at once.

For each section:
1. Briefly explain what you're capturing
2. Ask relevant questions
3. Confirm accuracy
4. Move to the next

Push for verbatim customer language — exact phrases are more valuable than polished descriptions because they reflect how customers actually think and speak, which makes copy more resonant.

---

## Sections to Capture

### 1. Product Overview
- One-line description
- What it does (2-3 sentences)
- Product category (what "shelf" you sit on—how customers search for you)
- Product type (SaaS, marketplace, e-commerce, service, etc.)
- Business model and pricing

### 2. Target Audience
- Target company type (industry, size, stage)
- Target decision-makers (roles, departments)
- Primary use case (the main problem you solve)
- Jobs to be done (2-3 things customers "hire" you for)
- Specific use cases or scenarios

### 3. Personas (B2B only)
If multiple stakeholders are involved in buying, capture for each:
- User, Champion, Decision Maker, Financial Buyer, Technical Influencer
- What each cares about, their challenge, and the value you promise them

### 4. Problems & Pain Points
- Core challenge customers face before finding you
- Why current solutions fall short
- What it costs them (time, money, opportunities)
- Emotional tension (stress, fear, doubt)

### 5. Competitive Landscape
- **Direct competitors**: Same solution, same problem (e.g., Calendly vs SavvyCal)
- **Secondary competitors**: Different solution, same problem (e.g., Calendly vs Superhuman scheduling)
- **Indirect competitors**: Conflicting approach (e.g., Calendly vs personal assistant)
- How each falls short for customers

### 6. Differentiation
- Key differentiators (capabilities alternatives lack)
- How you solve it differently
- Why that's better (benefits)
- Why customers choose you over alternatives

### 7. Objections & Anti-Personas
- Top 3 objections heard in sales and how to address them
- Who is NOT a good fit (anti-persona)

### 8. Switching Dynamics
The JTBD Four Forces:
- **Push**: What frustrations drive them away from current solution
- **Pull**: What attracts them to you
- **Habit**: What keeps them stuck with current approach
- **Anxiety**: What worries them about switching

### 9. Customer Language
- How customers describe the problem (verbatim)
- How they describe your solution (verbatim)
- Words/phrases to use
- Words/phrases to avoid
- Glossary of product-specific terms

### 10. Brand Values
- 4-6 values. Each one a short phrase a person could say out loud, never an abstraction like Integrity or Innovation
- One sentence of what it means, addressed to the customer ("you") when the value is a promise to them
- **What it costs us**, on every single value. This is the section's whole discipline: a value with nothing in its cost line is a slogan, and the cost is what makes the rest believable
- Where each one is enforced: a line of code, a published document, or a feature deliberately refused

Derive these from what the product has already refused and paid for, never from adjectives chosen in a meeting. The test for each: name the thing it stops us doing. If nothing comes, it is not a value the company holds yet. Keep the reader-facing list simple and put the enforcement citations in a short block at the end, so one document serves both the person pasting it into a deck and the person checking whether it is true.

When auto-drafting, propose candidate values for the user to confirm. Never invent a cost or an enforcement citation; leave the line blank and ask.

Values generate the voice and the refusals, so capture them before section 11 and keep them consistent with Differentiation (section 6) and Anti-Personas (section 7). If a value and an anti-persona disagree, one of them is wrong.

### 11. Brand Voice
- 3-5 voice attributes, each with what it means, what it doesn't mean, and a real line from existing copy
- Tone by context: how the voice shifts for support, launches, errors, sales, and social
- Brand words: terms you own, words you never use (with the reason)

Continued in [references/overflow.md](references/overflow.md).
