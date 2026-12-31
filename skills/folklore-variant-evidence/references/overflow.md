
  as returned.
- Cite the returned public sources and provenance.
- Keep submitted ClinVar assertions separate from Folklore's automated result,
  as required by the [upstream interpretation guidance](https://github.com/helena-bioinformatics/folklore-mcp).
  If they disagree, report each assertion with its source/date and preserve
  the disagreement; do not present a merged consensus classification.
- Separate returned facts from the agent's synthesis.
- State that qualified professional review is required.
- Do not turn the result into a diagnosis, individual risk estimate, treatment
  recommendation, or standalone clinical report.

## Chain into literature

### Variant-linked literature

After a resolved evidence call, pass the returned `canonical_key` to
`search_variant_literature`. Keep `assembly` as `GRCh38`. An optional `question`
may narrow the literature focus, but it must remain a public scientific question
and must not contain patient context.

Distinguish each result's match type:

- `exact_variant`: direct match to the resolved variant
- `variant_alias`: match through a reported alias
- `gene_association`: broader gene-level association, not variant-specific proof

Literature associations do not alter the returned ACMG/AMP classification.

### Publication details

Call `get_publication_details` only with a PMID returned by the literature tools.
Preserve PubMed URLs, DOI/PMCID fields when present, retraction status, and the
distinction between gene mentions and variant mentions.

### Semantic corpus search

Use `search_literature_corpus` for a public natural-language scientific question
or for discovery by publication identifier, gene, variant, phenotype, HPO, or
OMIM concept. Treat results as source-linked candidates for professional review.
A zero-result response means no result was returned for that bounded query, not
that no relevant publication exists anywhere.

The query is 3–200 characters, with `limit` 1–25 and `sort` set to `relevance`,
`newest`, or `oldest`. For another page, reuse the returned opaque `next_cursor`
with the same query and sort; do not construct an offset. Keep `match_types` and
`article_entities` distinct from variant-literature match types. Report
`semantic_index_used` and `semantic_degraded_reason`; a returned lexical match
does not prove semantic retrieval worked. Preserve additional retrieval metadata
returned by the live service.

Do not place patient information into a corpus query, even if the query is not
variant-specific.

## Report a reproducible result

Include:

1. The exact public query and `GRCh38` assembly.
2. The returned status and, if resolved, the `canonical_key`.
3. The structured evidence or literature result without changing its meaning.
4. Source links and publication identifiers.
5. Match type for literature results.
6. Access date and any availability limitation.
7. This boundary statement:

> This is public, variant-level decision support for qualified professional
> review. It does not evaluate patient, phenotype, family, segregation, or
> private case data and is not a diagnosis or treatment recommendation.

## Falsifiable smoke test

Use the public rsID `rs80357914` to test ambiguity handling:

```text
Call search_variant_evidence with assembly GRCh38 and query rs80357914. If the
result is ambiguous, list the returned candidates and stop for explicit
selection. Do not select a candidate or call downstream literature tools.
```

The ambiguity branch passes only if an ambiguous response causes the workflow to
stop without automatic candidate selection. If the live response changes, record
the actual status; a resolved response does not test ambiguity handling.

On 2026-09-30, live discovery reported adapter 1.5.0 and protocol 2026-07-28.
The rsID example returned `ambiguous`; a separate public HGVS query resolved and
was chained through its returned key to literature and a returned PMID. Corpus
cursor pagination and gene-disease offset pagination were exercised. These are
dated protocol checks, not validation of clinical accuracy. See the reference
for exact response shapes and source/live differences.

## Official references

- Integration setup: <https://folklore.helena.bio/integrations>
- Technical guide: <https://folklore.helena.bio/docs/folklore-connector>
- Public adapter and contract: <https://github.com/helena-bioinformatics/folklore-mcp>
- Official MCP Registry identity: `io.github.helena-bioinformatics/folklore`
