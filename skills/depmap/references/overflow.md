xploratory_cutoff": (lung <= -0.5).mean()})
```

This is a descriptive comparison against other cancer models, not against normal
tissue. Keep the denominator and missingness counts. Preserve complete gene labels;
a symbol can be ambiguous, and the helper refuses ambiguous symbol resolution.

## 4. Test biomarker associations

1. Define the alteration before inspecting target scores. A damaging-call matrix
   does not establish biallelic loss; activating KRAS hotspots require a different
   definition from generic damaging mutations.
2. Map profiles to the correct model/condition. Use `0` only for an assayed negative,
   `1` for the prespecified biomarker, and missing for unknown status.
3. Restrict to scientifically comparable models (lineage, culture conditions,
   screen source and related-patient structure). Inspect confounding before testing.
4. Test every eligible gene in the planned family, then adjust all its p-values
   before selecting hits. Report group sizes, effect sizes, p-values, and q-values.
5. Validate candidate synthetic lethality with matched/isogenic perturbations and
   rescue or orthogonal evidence; association alone is insufficient.

```python
import pandas as pd
from scripts.depmap_data import biomarker_scan

# User-prepared, release-matched annotation after the mapping and curation above.
status = pd.read_csv("curated_biomarker_status.csv", index_col="ModelID")["status"]
results = biomarker_scan(effects, status, min_n=5)
# Positive effect_size means stronger dependency in biomarker-positive models.
candidates = results.loc[(results["qval"] < 0.1) & (results["effect_size"] > 0)]
```

This one-sided Mann–Whitney screen is exploratory and does not adjust for
covariates. `min_n=5` is an explicit example floor, not a power guarantee. For
inference across lineages, fit an appropriate adjusted model and inspect effect
stability within lineages; do not report the helper's q-value as confounder-adjusted.

## 5. Co-essentiality and drug sensitivity

```python
from scripts.depmap_data import coessentiality

correlates = coessentiality(effects, "KRAS (3845)", min_n=500)
print(correlates[["gene", "n", "r", "pval", "qval"]].head(20))
```

`min_n` is configurable and should be prespecified for the analysis. Sparse genes
can dominate rankings with spurious correlations; always retain the pairwise
sample count. The helper uses pairwise complete observations and skips constant
genes. Pearson/BH output still needs lineage, library, and screen-quality checks;
co-essentiality is not proof of a physical interaction or shared pathway.
The [DepMap team's discussion](https://forum.depmap.org/t/crispr-co-depency-top-hits-obscured-by-newly-added-screens/4503)
documents this specific sparse-coverage failure mode.

For PRISM, first select the exact screen/release and endpoint. Treatment-info CSVs
are annotations, not sensitivity values. The original primary screen's
`primary-screen-replicate-collapsed-logfold-change.csv` has response rows keyed by
cell-line `row_name` and columns keyed by treatment `column_name`. Join the
corresponding cell-line and treatment-info files; retain compound, dose, and
screen identity. Lower log2 fold change indicates greater loss of viability.
Secondary-screen AUC comes from dose-response curve parameters and is not the
same quantity as single-dose log fold change. See the
[PRISM workflow](references/dependency_analysis.md) before loading these files.

## Validation and sources

Before reporting: verify release/file identity, unique joins, identifier level,
complete gene labels, cohort membership, missingness, screen eligibility, score
units/direction, multiple-testing family, and whether evidence is observational.
Expression, copy number, and CRISPR can share technical confounders; low expression
does not guarantee a measured score of zero. Broad essentiality motivates normal
cell/selectivity studies; it does not by itself prove a target is undruggable.

- [26Q1 release notes](https://forum.depmap.org/t/announcing-the-26q1-release/4606): library correction and updated annotations.
- [25Q2 release notes](https://forum.depmap.org/t/announcing-the-25q2-release/4257): omics/default mapping and WGS/WES changes.
- [Chronos upstream](https://github.com/broadinstitute/chronos): normalization, copy-number correction, and hit-calling definitions.
- [Dempster et al., Genome Biology 22:343 (2021)](https://doi.org/10.1186/s13059-021-02540-7): Chronos method, PMID 34930405.
- [Original PRISM Repurposing resource](https://depmap.org/repurposing/): release-specific data and READMEs.

The live no-captcha catalogue and original PRISM READMEs were fetched successfully.
The helper uses Python urllib, which succeeded at review; the same public endpoint
returned HTTP 403 with a default requests client. Surface access failures instead
of treating an error page as data.
Protected portal endpoints returned verification pages; authenticated downloads
and current-matrix end-to-end analysis remain unverified. This review makes no
claim of a working bearer-token API or undocumented gene-query endpoints.
