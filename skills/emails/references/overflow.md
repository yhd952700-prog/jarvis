- Seasonal promotions
- Product updates
- Industry news roundup
- Pricing updates

**For detailed email type reference**: See [references/email-types.md](references/email-types.md)

---

## Email Copy Guidelines

### Structure
1. **Hook**: First line grabs attention
2. **Context**: Why this matters to them
3. **Value**: The useful content
4. **CTA**: What to do next
5. **Sign-off**: Human, warm close

### Formatting
- Short paragraphs (1-3 sentences)
- White space between sections
- Bullet points for scanability
- Bold for emphasis (sparingly)
- Mobile-first (most read on phone)

### Tone
- Conversational, not formal
- First-person (I/we) and second-person (you)
- Active voice
- Read it out loud. Does it sound like a person?

### No AI Tells

Subscribers learn to recognize generated email fast, and they stop reading. Write from the specific thing you want them to know or do.

Never write these:
- **Contrast reveals**: "It's not X, it's Y." "Not because X. Because Y." State Y directly, with the reason.
- **Negation lists**: "No X, no Y, no Z." Say what does happen. One plain absence ("No card required") is fine.
- **Trailing pile-ons**: a full claim, then a comma and more restating clauses. End the sentence at the claim.
- **Self-answered questions and colon reveals**: "The result? 3x faster." "The best part: it learns." FAQ questions and a question in the reader's own voice are fine.
- **Stock phrases**: "Say goodbye to," "X, reimagined," "Unlock the power of," "Take it to the next level," "Here's the thing."
- **Em dashes** in subject lines and preview text, and at most one or two in a long email.

Email-specific tells:
- **Subject-line bait**: fake "Re:" or "Fwd:", "You won't believe...", "🔥 Big news." The subject should hold up if it's the only line they read.
- **Stock openers**: "I hope this email finds you well," "Just checking in," "Great news!" Open with the reason you're writing.
- **Sign-off filler**: "Feel free to reach out if you have any questions." Ask for one specific action, or end.

For the full blacklist, use the **copywriting** skill's AI-tells reference.

### Length
- 50-125 words for transactional
- 150-300 words for educational
- 300-500 words for story-driven

### CTA Guidelines
- Buttons for primary actions
- Links for secondary actions
- One clear primary CTA per email
- Button text: Action + outcome

**For detailed copy, personalization, and testing guidelines**: See [references/copy-guidelines.md](references/copy-guidelines.md)

---

## Correcting an Existing Sequence

When the job is to repair or correct a draft, change what is wrong and keep what is right.

- Rewrite or remove only the lines the facts contradict or can't support, plus what the request names (a typo, the tone, the length)
- Keep everything the facts support: what the product does and for whom, its specifics, the terms of the offer, the structure and timing
- Add no claim, section, or email the request didn't ask for

A corrected sequence that is accurate but has lost the draft's accurate specifics is a rewrite. The reader lost content nobody asked to remove.

---

## Output Format

When the request fixes the output ("only the corrected sequence," "return the four emails"), deliver those emails and nothing else: no change log, no list of what you removed, no notes after the last email. Anything else goes in a separate message.

### Sequence Overview
```
Sequence Name: [Name]
Trigger: [What starts the sequence]
Goal: [Primary conversion goal]
Length: [Number of emails]
Timing: [Delay between emails]
Exit Conditions: [When they leave the sequence]
```

### For Each Email
```
Email [#]: [Name/Purpose]
Send: [Timing]
Subject: [Subject line]
Preview: [Preview text]
Body: [Full copy]
CTA: [Button text] → [Link destination]
Segment/Conditions: [If applicable]
```

### Metrics Plan
What to measure and benchmarks

---

## Task-Specific Questions

1. What triggers entry to this sequence?
2. What's the primary goal/conversion action?
3. What do they already know about you?
4. What other emails are they receiving?
5. What's your current email performance?

---

## Tool Integrations

### Gmail Third-Party Send As Migration

**Checked December 6, 2026:** [Google ends third-party "Send as" in January 2027](https://support.google.com/mail/answer/22370). Check whether any sequence depends on personal Gmail sending as a non-Google address. Google-hosted Gmail-to-Gmail identities and Workspace Send as remain supported. A sequence sent directly by an ESP through its own authenticated domain is outside this Gmail feature change.

For affected senders, use the provider's native interface or a mail client/automation tool connected directly through the provider's supported SMTP/API, using its approved OAuth or SMTP credentials. Alternatively, intentionally migrate the domain to a Google-hosted Workspace mailbox/alias. Do not present adding external SMTP inside the retiring personal Gmail feature as the migration. [Google's transition guide](https://support.google.com/mail/answer/17101213) describes the supported options.

Test From, Reply-To, replies, authentication alignment, bounces, and a small end-to-end sequence before switching all sends. Carry over suppression/unsubscribe lists and automation state so a reconnect neither re-enrolls customers nor duplicates queued messages. Classify bounces from provider evidence; do not infer a provider-wide incident from a single 550.

For implementation, see the [tools registry](https://github.com/coreyhaines31/marketingskills/blob/main/tools/REGISTRY.md). Key email tools:

| Tool | Fits | MCP | Guide |
|------|----------|:---:|-------|
| **Customer.io** | Behavior-based automation | ✓ | [customer-io.md](https://github.com/coreyhaines31/marketingskills/blob/main/tools/integrations/customer-io.md) |
| **Mailchimp** | SMB email marketing | ✓ | [mailchimp.md](https://github.com/coreyhaines31/marketingskills/blob/main/tools/integrations/mailchimp.md) |
| **Nitrosend** | AI-native email (sequences via prompts) | ✓ | [nitrosend.md](https://github.com/coreyhaines31/marketingskills/blob/main/tools/integrations/nitrosend.md) |
| **Resend** | Developer-first transactional and event-triggered automations | ✓ | [resend.md](https://github.com/coreyhaines31/marketingskills/blob/main/tools/integrations/resend.md) |
| **SendGrid** | Transactional email at scale | - | [sendgrid.md](https://github.com/coreyhaines31/marketingskills/blob/main/tools/integrations/sendgrid.md) |
| **Kit** | Creator/newsletter focused | ✓ | [kit.md](https://github.com/coreyhaines31/marketingskills/blob/main/tools/integrations/kit.md) |
| **AXL** ◆ | Email inside an all-in-one CRM and sales platform | ✓ | [axl.md](https://github.com/coreyhaines31/marketingskills/blob/main/tools/integrations/axl.md) |

---

## Related Skills

- **lead-magnets**: For planning lead magnets that feed into nurture sequences
- **churn-prevention**: For cancel flows, save offers, and dunning strategy (email supports this)
- **onboarding**: For in-app onboarding (email supports this)
- **copywriting**: For landing pages emails link to
- **ab-testing**: For testing email elements
- **popups**: For email capture popups
- **revops**: For lifecycle stages that trigger email sequences
