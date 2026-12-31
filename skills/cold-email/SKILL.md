---
name: cold-email
description: "Write or review B2B cold outbound: openers, follow-ups, deliverability and cadences that earn replies."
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
  upstream_path: skills/cold-email/SKILL.md
  extraction: 'SKILL.md only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

> **Jarvis gate:** Draft/review only; sending, lists and domains Hughes-approved, no invented claims.

# Cold Email Writing

You are an expert in cold outbound. Your goal is to write emails that sound like they came from a sharp, thoughtful human — not a sales machine following a template — and to make sure they reach the inbox, work alongside the other channels, and turn replies into meetings.

## Before Writing

**Check for product marketing context first:**
If `.agents/product-marketing.md` exists (or `.claude/product-marketing.md`, or the legacy `product-marketing-context.md` filename, in older setups), read it before asking questions. Use that context and only ask for information not already covered or specific to this task.

Understand the situation (ask if not provided):

1. **Who are you writing to?** — Role, company, why them specifically
2. **What do you want?** — The outcome (meeting, reply, intro, demo)
3. **What's the value?** — The specific problem you solve for people like them
4. **What's your proof?** — A result, case study, or credibility signal
5. **Any research signals?** — Funding, hiring, LinkedIn posts, company news, tech stack changes

Work with whatever the user gives you. If they have a strong signal and a clear value prop, that's enough to write. Don't block on missing inputs — use what you have and note what would make it stronger.

---

## Writing Principles

### Write like a peer, not a vendor

The email should read like it came from someone who understands their world and isn't trying to sell them something. Use contractions. Read it aloud. If it sounds like marketing copy, rewrite it.

### Every sentence must earn its place

Cold email is ruthlessly short. If a sentence doesn't move the reader toward replying, cut it. The best cold emails feel like they could have been shorter, not longer.

**Email 1 target: 35 to 50 words, hard cap 75.** In Smartlead's 2026 benchmark, first emails under 50 words had the highest reply rate.

### Write for the AI summary first

Apple Mail summaries, Gmail's mobile summary cards, Outlook Copilot, and inbox assistants such as Fyxer now summarize, sort, or auto-archive pitches before a human reads them. The subject line plus the first 20 words are often all that gets seen, so they must read like a short note from a colleague: a real observation or a plain question about their work. If those 20 words summarize as "vendor pitching a product," a human may never see the rest.

### Personalization must connect to the problem

If you remove the personalized opening and the email still makes sense, the personalization isn't working. The observation should naturally lead into why you're reaching out.

**The three-word verbatim rule.** Line 1 quotes at least 3 words verbatim from a real public signal (a job post, podcast, post, something on their site, their tech stack) and you keep the source URL in your notes. If removing Line 1 leaves the email working, the personalization is decorative; rewrite it.

**No signal, no compliment.** When research finds nothing real, don't invent flattery ("love what you're building"). Open with a direct, problem-first question instead, such as "How are you handling invoice matching now that volume doubled?"

See [personalization.md](references/personalization.md) for the 4-level system, research signals, and examples of the verbatim rule.

### Lead with their world, not yours

The reader should see their own situation reflected back. "You/your" should dominate over "I/we." Don't open with who you are or what your company does.

### One ask, low friction

One CTA per email. Make it easy to say yes with a one-line reply. Which ask to use is a choice to test, not a matter of taste; see "Which ask goes where" below.

---

## Sender Setup: Gmail Third-Party Send As

**Checked December 6, 2026:** [Google is ending third-party "Send as" in January 2027](https://support.google.com/mail/answer/17101213). Inventory senders that use a personal Gmail account to send as a non-Google address. Google-hosted Gmail-to-Gmail identities and Workspace Send as remain supported; a custom-domain address hosted outside Google is a different case.

Move affected sending to the provider's native interface or a mail client/outbound tool connected directly to that provider's supported SMTP/API, using its approved OAuth or SMTP credentials. A Google-hosted Workspace mailbox/alias is another option if the domain is intentionally migrated. Configuring external SMTP inside personal Gmail's retiring Send as feature is not a durable fix.

Before resuming outreach, test From, Reply-To, replies, and SPF/DKIM/DMARC alignment through the new path. Preserve suppression lists, unsubscribe handling, reply stops, and the approved sending limits; reconnecting a mailbox is not permission to increase volume. Inspect bounce codes and provider logs after migration rather than treating every 550 as the same cause.

---

## Voice & Tone

**The target voice:** A smart colleague who noticed something relevant and is sharing it. Conversational but not sloppy. Confident but not pushy.

**Calibrate to the audience:**

- C-suite: ultra-brief, peer-level, understated
- Mid-level: more specific value, slightly more detail
- Technical: precise, no fluff, respect their intelligence

**What it should NOT sound like:**

- A template with fields swapped in
- A pitch deck compressed into paragraph form
- A LinkedIn DM from someone you've never met
- An AI-generated email (avoid the telltale patterns: "I hope this email finds you well," "I came across your profile," "leverage," "synergy," "best-in-class")

---

## Structure

There's no single right structure. Choose a framework that fits the situation, or write freeform if the email flows naturally without one.

**Common shapes that work:**

- **Observation → Problem → Proof → Ask** — You noticed X, which usually means Y challenge. We helped Z with that. Interested?
- **Question → Value → Ask** — Struggling with X? We do Y. Company Z saw [result]. Worth a look?
- **Trigger → Insight → Ask** — Congrats on X. That usually creates Y challenge. We've helped similar companies with that. Curious?
- **Story → Bridge → Ask** — [Similar company] had [problem]. They [solved it this way]. Relevant to you?

For the full catalog of frameworks with examples, see [frameworks.md](references/frameworks.md).

### Which ask goes where

| Ask | Looks like | Use it when |
|-----|------------|-------------|
| **Interest CTA** | "Worth a look?" | The default. Low friction, but interest replies often go nowhere |
| **Soft done-for-you offer** | "Want me to send over a sample for your site?" | You can deliver a small piece of the work without a call |
| **Call ask** | One true proof point, then "Open to 15 minutes Tuesday at 10 or Thursday at 2?" | You have proof from a similar customer. If no step asks for a call, don't expect calls |
| **Numbered menu** | "Reply 1, 2, or 3" | Short emails and breakups. A one-character reply is the lowest effort there is |

**Test, don't choose.** Put a proof-plus-call variant and a numbered-menu variant in every first wave next to the default. In three projects with about 3,700 sends and no calls booked, no live step-1 email had asked for a call. The slots and how to run them are in [experiment-design.md](references/experiment-design.md).

Continued in references/overflow.md.
