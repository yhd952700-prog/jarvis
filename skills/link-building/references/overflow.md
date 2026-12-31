Draft outreach for the user to approve and send. Don't send outreach on the user's behalf without explicit approval of the list and the copy.

## Step 5: Know the Rules and the Risk

Google's spam policies (updated 2026-08-28) treat links "primarily for the purpose of manipulating search rankings" as link spam. That includes buying links that pass ranking credit, exchanging goods or services for links, excessive link exchanges, automated link creation, and keyword-rich anchors in guest posts, advertorials, or press releases distributed elsewhere. Paid links are inside the policy when they carry `rel="sponsored"` or `rel="nofollow"`.

Many teams buy placements anyway. Whether to is the user's decision. Your job is to make sure they decide with the facts, then help them do it well:

- **Say what's paid and what the rule is, once.** A followed link that was paid for is outside Google's policy. The likely outcomes are that Google ignores the link or, for a large or obvious pattern, issues a manual action. After the user has chosen, don't repeat the warning on every message.
- **A paid placement with a sponsored or nofollow link is inside the policy.** Sponsored listings, newsletter placements, and paid "best X" inclusions also need a disclosure. They can still be worth it for AI citations and referral traffic.
- **Products in exchange for a review-with-link count as payment.** The link needs a qualifying attribute.
- **Link swaps are fine in moderation and when relevant.** Partner pages built only to cross-link are not.
- **Guest posts are for reach and expertise.** Use branded or plain anchors in author bios and body links.
- **If the user buys followed placements** (through a marketplace, an agency, a paid guest post, or an insertion into an existing article), judge each site on its own: topic fit, real organic traffic, and what else it links out to. Favor a few relevant placements over volume, keep anchors branded or plain, and never promise a ranking lift.
- **Say when a format carries more risk.** Rented links stop working when the payment stops. Sitewide or footer link packages and exact-match anchors are the easiest patterns to detect.
- **Don't use private blog networks or automated link creation.**

How to check a site before paying, how to vet a link vendor, what to do after a manual action, and when a disavow file is warranted (rarely) are in [references/risk-policy.md](references/risk-policy.md).

## Step 6: Anchors and Pace

- **Let other people choose the anchor text.** Natural profiles are mostly branded, URL, and generic anchors. Ask for the link and leave the wording to them.
- **Don't plan a link velocity.** There's no safe or unsafe number of links per month for earned links. A sudden spike of low-quality links is a symptom of buying them, and the problem is the links themselves.
- **Spread links across pages that need them.** Concentrating every link on one commercial page with matching anchors is the pattern spam reviews look for.

## Step 7: Measure Both Outcomes

| Metric | How | Cadence |
|---|---|---|
| **New referring domains to target pages** | Ahrefs, Semrush, DataForSEO, or Search Console's Links report | Monthly |
| **Rankings for target queries** | Rank tracker or Search Console average position for the page | Monthly; expect lag of weeks to months |
| **Mentions on AI-cited pages** | Count of target pages that now mention you, linked or not | Monthly |
| **AI mention and recommendation rate** | Prompt tracking for the target prompts (see **ai-seo**) | Monthly |
| **Outreach funnel** | Prospects qualified, contacted, replied, placed | Weekly |
| **Referral traffic and conversions** | Analytics, by referring domain | Monthly |

Report placements by target page. A total link count hides where the links went: ten links to the blog don't help a pricing page that's losing.

## Running It as a Loop

Link building works as a weekly habit more than a campaign. The **marketing-loops** skill's backlink-prospecting loop runs this skill on a schedule: find new targets, qualify them, draft outreach for approval, and track who has already been contacted. Its brand-mention loop sends unlinked mentions here for reclamation.

## Tools

Each tool is listed with what it is and when to reach for it. Name the ones that fit the user's situation, more than one where several do, and say when a route costs money.

| Tool | What it is | Reach for it when |
|---|---|---|
| [Ahrefs](../../tools/integrations/ahrefs.md) | Backlink index and site explorer | Running a page-level link gap or pulling a competitor's referring domains |
| [Semrush](../../tools/integrations/semrush.md) | SEO suite with backlink analytics and a gap tool | The team already works in Semrush |
| [DataForSEO](../../tools/integrations/dataforseo.md) | Pay-per-call backlink and SERP API | Pulling link data from a script without a seat-based subscription |
| Moz | Link index with Link Explorer | The team already works in Moz |
| Search Console Links report | Google's own list of links to your site, free | Checking your own links with no budget |
| Search operators | Free queries such as `intitle:` and `inurl:` | Finding list, resource, and "best X" pages with no budget |
| [Exa](../../tools/integrations/exa.md) | Search API that finds pages by meaning | Finding pages that cover a topic without sharing its keywords |
| [Firecrawl](../../tools/integrations/firecrawl.md) | Crawl and scrape API | Reading prospect pages in bulk to check for mentions, dead links, or contact details |
| Google Alerts, mention monitors | Alerts for new pages that name your brand | Catching unlinked mentions as they publish |
| [Hunter](../../tools/integrations/hunter.md) | Email finder by domain | The site's own about or contact page has no address for the editor |
| [LinkDR](https://linkdr.com) | Managed placement service that sources sites, pitches editors, and confirms links go live | There's budget, no time, and the user wants the outreach done for them |
| [Serpzilla](https://serpzilla.com) | Self-serve marketplace of publisher sites selling guest posts, insertions into existing pages, and monthly rented links, with an MCP server | There's budget, little time, and the user wants to pick each site and price themselves |
| [Collaborator](https://collaborator.pro), [WhitePress](https://www.whitepress.com), [Adsy](https://adsy.com) | Self-serve marketplaces for paid guest posts and articles on publisher sites | The same need; compare catalogs for the user's language and niche |

Placements bought through a managed service or a marketplace are paid links. Say so, give the rule and the risk from Step 5, and run the site checks in [references/risk-policy.md](references/risk-policy.md) on each site.

## Output Format

For a link building plan, deliver:

1. **Diagnosis:** whether links are the bottleneck for each target page, with the page-level gap
2. **Assets:** what exists to link to, and what to build first if nothing does
3. **Tactic mix:** the three or four tactics to run first, with why
4. **Prospect list:** qualified targets with the page, the contact, the angle, and whether engines cite it
5. **Outreach drafts:** for approval, one per tactic at minimum
6. **Risk notes:** anything in the current profile or a proposed purchase that falls outside Google's policy, with the risk stated
7. **Measurement:** targets for referring domains, rankings, and AI mentions at 30 and 90 days

## Related Skills

- **seo-audit**: diagnose whether a page's problem is authority or the page itself
- **content-strategy**: link-earning formats and linkable assets
- **free-tools**: tools and calculators that earn links
- **public-relations**: journalist requests, data-led PR, podcasts
- **directory-submissions**: the foundation layer of links and discovery
- **referrals**: review programs for G2, Capterra, and other review platforms
- **community-marketing**: Reddit and community participation
- **ai-seo**: citation mix, prompt tracking, and on-site work for AI answers
- **competitor-profiling**: competitors' referring domains and link sources
- **cold-email**: outreach mechanics and deliverability
- **marketing-loops**: the backlink-prospecting and brand-mention loops
