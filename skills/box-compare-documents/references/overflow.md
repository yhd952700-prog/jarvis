# Overflow (continued from SKILL.md)

**Box AI pass:** (1) `ai_qa_multi_file` `{ "file_ids", "question": "List the section headings or topics each document covers, in order, naming the document." }`; (2) build the topic list, then `ai_qa_multi_file` "For each topic: <topics>. Quote what each document says, word for word for numbers, dates, durations, obligations and conditions. Name the document for every quote. 'Not addressed' if absent. Then list anything in only one document." Over 10 topics: groups of ~10, in sequence. Map quotes to files by citation `id`.

**Without Box AI:** `get_file_content` on up to 6 documents. Too long to hold: read headings, then only sections matching the topics, marking others "not checked". More than 6: compare the first 6 and offer the rest. Scans: `get_download_url` with OCR if available, else say so.

## 3. Make sense of it

**Align by topic, not page.** Rows by type:

- **Contracts:** parties, term and renewal, termination, fees and payment, price changes, liability cap, indemnities, IP, confidentiality, data protection and security, SLAs, warranties, governing law and venue, assignment, notices. Renumbering alone isn't a difference.
- **Proposals:** scope and deliverables, price and payment, timeline, team, assumptions and exclusions, terms and risks, references.
- **Policies and SOPs:** scope, definitions, the rule, thresholds, approvals, exceptions, effective date, owners.
- **Other:** A's headings as rows, plus topics only in B.

**Classify:** Same · Changed · Only in A · Only in B (wording that keeps meaning, "shall" → "will", is Same, "wording only").

**Rank by materiality** with a few words of reason: **High:** money (fees, caps, penalties, escalators), duration (term, notice, renewal type), liability and indemnity, IP, data handling, termination rights, exclusivity, scope added or dropped, obligations that moved between parties; say who it favours from the base's side ("notice cut 90 to 30 days: less time to exit"). **Medium:** process, dates not changing obligations, SLAs without credits, contacts. **Low:** definitions that don't change scope, formatting, numbering, boilerplate.

**Only in one document** is often the biggest finding (a silently dropped cap, audit right or termination for convenience is High): give it its own section. **Quote** numbers, dates and conditions; if Box AI's wording and citation disagree, trust the citation and mark the row unconfirmed. No scoring here; offer `proposal-evaluation`.

## 4. Show it

Text table first (below), with the most material difference in one sentence. After it, for more than about 10 rows or 3+ documents on a page-capable client, build `references/comparison-page.md` (load `box-brand-kit` first).

```
**<A> vs <B>:** <n> differences, <n> high. <Headline.>
| Topic | <A> | <B> | Change | Matters |
| Liability cap | 12 months' fees (§9.2) | not addressed | Only in A | High: cap removed |
**Only in one:** <topic> (<doc>): "<quote>"
Sources: [<A>](https://app.box.com/file/<id>) · [<B>](https://app.box.com/file/<id>)
```

Show High and Medium; Low on request.

## Next step and edge cases

Contracts → check B against the playbook (`contract-review`); several documents → key fields table (`folder-to-table`). One file found: ask for the other. An invisible id: compare the rest if ≥2 remain. Very different documents (NDA vs MSA): compare shared topics, list the rest as "only in one". Large files via Box AI: mark "not addressed" rows "may be past the first 1 MB".
