# Overflow (moved from SKILL.md, 8000-char budget)


- Show content types with total, published, draft-only, potentially unreferenced entries, and field count.
- Show every Component with its ID, coded/composite kind, content/design property and slot counts,
  and Fragment instance count.
- Show every Experience Template with its ID, property and slot counts, and Experience instance count.
- Show the names and IDs of Experiences, Fragments, and Data Assemblies, including the template or
  component used by each instance where available.
- When Rich Text fields exist, show total, populated, empty, and Entry-link counts for each field. If no
  Rich Text fields exist, say so explicitly.

Treat “potentially unreferenced” as a discovery signal, not proof that an entry is unused: page roots and
entries loaded directly by an application may correctly have no incoming Contentful entry links.

Then offer concrete questions based on the actual names in that inventory. Useful examples include:

- Which content types have the most entries?
- Which fields are rarely populated for `<actual content type>`?
- For `<actual content type>.<actual Rich Text field>`, how many entries are empty or populated, and how many contain Entry links?
- Which entries are potentially unreferenced, and could any be page roots or loaded directly by the application?
- What entry types link to `<actual content type>`?
- Which locales have gaps for `<actual content type>`?
- Which Components and Experience Templates already exist, and how many instances use each one?
- Which Data Assemblies exist, and which components or templates refer to them?

Tell the user that the snapshot is ready, show four to six relevant examples, and invite them to ask any
other question about the space. Always include the Rich Text completeness and potentially-unreferenced-entry
examples so users discover those capabilities; when the snapshot has no Rich Text fields, make the example
conditional instead of implying that one exists. The deterministic metrics above are expected; do not invent
business meaning that the data does not show.

## Analyze the snapshot

Read [references/database.md](references/database.md) when writing a query. Run one read-only query at a time.
For example, if the user asks which Rich Text fields are empty or contain Entry links, identify the field
from the inventory and query its localized values rather than guessing from the raw payload:

```bash
node scripts/main.js query --snapshot <snapshot-path> --sql '<SELECT statement>'
```

The command permits only `SELECT`, `WITH`, and `EXPLAIN`, caps returned rows, disables extensions, and opens SQLite read-only. Prefer counts and grouped summaries before requesting large row sets. Avoid selecting `raw_json` unless the question needs the full resource payload, because it may contain customer content.

For questions about component and experience terms and relationships, read [references/entities.md](references/entities.md). Keep factual domain explanation separate from what the snapshot proves.

## Refresh

A snapshot is immutable evidence from one point in time. If the user needs current data, create a new snapshot with `node scripts/main.js fetch`; do not overwrite the prior one.
