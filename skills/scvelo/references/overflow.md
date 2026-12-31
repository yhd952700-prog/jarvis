 2,000 cells, universal unspliced fraction, or
rule that root cells must have the highest unspliced/spliced ratio. Coverage of
relevant kinetic states and measurement quality matter. Negative velocity can
represent repression or model misspecification; it is not by itself evidence
that layers were swapped.

## Output interpretation

| Field | Interpretation |
| --- | --- |
| `layers['velocity']` | Model-estimated derivative in processed gene-expression space |
| `var['velocity_genes']` | Genes selected for the velocity graph; distinct from all HVGs |
| `layers['Ms']`, `layers['Mu']` | Neighbor-averaged linear-scale spliced/unspliced expression |
| `layers['fit_t']` | Gene-specific fitted time coordinates, dynamical model only |
| `var['fit_alpha/beta/gamma']` | Fitted rates on the model's inferred scale; not calibrated physical rates |
| `var['fit_likelihood']` | Relative model-fit diagnostic; not a posterior probability of biological truth |
| `uns['velocity_graph']` | Sparse positive cosine correlations for candidate transitions; not row-stochastic |
| `obsm['velocity_umap']` | Projected vectors, only after embedding computation/plotting |
| `obs['velocity_pseudotime']` | Graph-based relative ordering |
| `obs['latent_time']` | Coupled dynamical ordering; normally scaled 0–1, not elapsed hours |
| `obs['velocity_length']` | Processed-space vector magnitude; not physical cell speed |
| `obs['velocity_confidence']` | Neighbor velocity coherence, not calibrated uncertainty |

For fate probabilities use an explicitly normalized transition kernel and a
validated terminal-state definition; see the optional CellRank example in the
reference. PAGA requires optional igraph and compatible Scanpy internals; it is
not part of the tested core workflow or a substitute for fate inference.

## Troubleshooting

| Problem | Action |
| --- | --- |
| Missing or mismatched layers | Revisit quantification and explicit ID alignment; X cannot substitute for unspliced counts |
| Very few velocity genes | Inspect depth, state coverage and phase portraits before altering thresholds |
| Smooth but implausible arrows | Check model assumptions, batch geometry and individual genes; compare independent evidence |
| Nonfinite fit or empty graph | Stop interpretation and investigate degenerate features/coverage |
| Excessive memory or fitting time | Use a justified gene set and `n_jobs=1`; account for dense moments and fit arrays |
| Stochastic failure on NumPy 2 | Use a separately validated compatible legacy stack or explicitly reconsider the model |
| pandas `unique` error in fit/plot | Use the tested pandas 2.3.3 pin |

## Sources and verification scope

Reviewed 2026-10-01 against the [released source](https://github.com/theislab/scvelo/tree/v0.3.4),
[API](https://scvelo.readthedocs.io/en/latest/api.html),
[kinetic-model caveats](https://scvelo.readthedocs.io/en/latest/perspectives/Perspectives.html),
and [AnnData loom reader](https://anndata.readthedocs.io/en/stable/generated/anndata.io.read_loom.html).
The main paper is [Bergen et al., 2020](https://doi.org/10.1038/s41587-020-0591-3).
Synthetic execution tests verify software contracts and file/figure production;
they do not establish biological accuracy, identifiability or dataset-specific
parameter recovery. Optional CellRank/PAGA analyses remain source-reviewed,
illustrative extensions. No authenticated remote service is used.
