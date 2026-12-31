m alternative candidates that will be tested separately.

Read [thermodynamics.md](references/thermodynamics.md) before interpreting these
values. Full oligos longer than 60 bases are reported as unresolved; they are never
silently truncated. Modified bases and degenerate mixtures require a suitable model.
Thermodynamic predictions support ranking and experimental planning, not a blanket
claim of primer quality.
Nonfinite Tm or a Tm at/below absolute zero is rejected as a calculation/input
failure; such a result must not be ranked as an ordinary low-Tm primer.

## 3. Screen amplification products

Read [specificity.md](references/specificity.md) before making a specificity claim.
Search each primer on both strands and pair inward-facing binding sites. A binding
hit alone is not an amplicon; absence of a reported hit is not proof of absence.

### Exhaustive bounded local search

```bash
  --pairs pairs.tsv --reference "$SKILL_DIR/assets/demo-template.fasta" \
  --expected expected.tsv --engine exhaustive \
  --min-product 40 --max-product 1000 --max-mismatches 2 \
  --three-prime-bases 5 --max-three-prime-mismatches 0 \
  --output specificity.json
```

This enumerates full-length, ungapped binding sites in a **bounded local reference**
and checks F/R, R/F, F/F, and R/R products for each pair. Reference ambiguity is
treated conservatively as unresolved sequence; it cannot establish a clean result.
The mismatch limits are a search model, not a validated polymerase discrimination
rule. Tight 3-prime thresholds can exclude amplifiable mismatched sites; broaden
the search when evaluating that uncertainty.

Use `--circular RECORD_ID` for a circular molecule. Wrapped products use canonical
start coordinates and unwrapped ends greater than the reference length; only
products spanning at most one molecule are considered. Caps on comparisons, hits,
and products prevent unbounded work; hitting a cap makes the result incomplete.

### BLAST-assisted local search

```bash
  --pairs pairs.tsv --reference "$SKILL_DIR/assets/demo-template.fasta" \
  --expected expected.tsv --engine blast \
  --min-product 40 --max-product 1000 --max-mismatches 2 \
  --three-prime-bases 5 --max-three-prime-mismatches 0 \
  --output specificity-blast.json
```

The script builds a temporary local BLAST database, runs short-query alignment,
rechecks complete primer-length candidate sites, and records commands and versions.
It checks configured hit limits and tool failures. BLAST discovery is heuristic:
successful execution and unsaturated limits do not establish exhaustive coverage.
The reference is loaded in memory; plan memory and search bounds for large genomes.
The small example verifies execution, not human-genome sensitivity or scalability.

For broader public-reference screening, follow the official NCBI Primer-BLAST
workflow in [specificity.md](references/specificity.md), choosing the organism,
database, intended templates, maximum product length, and mismatch policy deliberately.
Submitting a sequence sends it to NCBI; keep local-only work local. Primer-BLAST
is not a documented REST API implemented by these scripts.

### Interpret the result

- `potential_off_target`: inspect every unexpected product, including its orientation,
  length, mismatch positions, and reference identity; redesign or justify its relevance.
- `intended_target_not_found`: resolve mapping, reference, sequence, and search problems
  before drawing specificity conclusions.
- `no_expected_target`: results are a product inventory, without a target-specific
  conclusion. Supply all intended product intervals for the assay.
- `incomplete`: reference uncertainty, resource limits, or failed computation leaves
  the conclusion unresolved. Inspect the reported reason and repeat appropriately.
- `no_off_target_found_within_search_scope`: state the exact reference and search
  model. Check the report's exhaustive/heuristic flags; this is not empirical validation.

For a multiplex reaction, add `--multiplex` to the specificity command as well as
the thermodynamics command. The specificity tool then searches every cross-pair
oligo combination, retaining the original oligo identities and tails. It treats
cross-pair products as unintended; intentionally shared-primer designs require
explicit standalone combinations with reviewed expected products. The
`--max-panel-combinations` cap defaults to 10,000 and is checked before expansion.
Thermodynamic `--multiplex` checks structures; specificity `--multiplex` checks
reference products. Both are necessary for this panel assessment.

## 4. Validate the assay and deliver evidence

Select candidates using assay purpose, coverage, specificity evidence, and chemistry,
not just the lowest Primer3 penalty. Preserve multiple candidates when uncertainty
remains. Follow [design-workflows.md](references/design-workflows.md) for the relevant
experimental checks: expected product identity/size, negative and no-template controls,
genomic contamination controls for RT-qPCR, and efficiency/dynamic-range assessment
when quantification is intended. A single melt peak alone does not prove identity.

Deliver the completed [report template](assets/assay-report-template.md), pair TSV,
design/thermodynamic/specificity JSON, and source manifest. Include:

1. Exact ordering sequences, separated annealing cores and tails, primer lengths,
   intended product coordinates/size, and any relevant transcript/junction mapping.
2. Chemistry and model settings; engine versions; reference accession/release, source,
   retrieval date, and file hashes; explicit exclusions and rationale.
3. Intended and potential unintended products; uncertainty from unknown bases,
   incomplete references, heuristic searches, caps, and unsupported assay chemistry.
4. Experimental evidence actually obtained, outstanding validation, and the reason
   for each recommended candidate. Label untested candidates accurately.

## Validation and limits of this implementation

The repository suite at `tests/primer-design/` exercises actual Primer3 calculations,
orientation and coordinate reconstruction, masking, tails, concentration handling,
off-target product geometry, mismatch/ambiguity behavior, failure states, and local
BLAST integration when its executables are installed. Synthetic fixtures establish
software behavior; they do not validate a biological assay or prove genome-wide recall.

Tools return 0 when their computation completes, 1 for a completed design with no
candidates or incomplete long-oligo thermodynamics, and 2 for invalid input or tool
failure. Read the JSON scientific status even after exit 0: finding an off-target is
a successfully completed calculation. See the input contract for screen-specific exits.

## Citing Scientific Agent Skills

If used in published work, cite the upstream methods in [sources.md](references/sources.md)
and [Scientific Agent Skills](https://arxiv.org/abs/2609.00065). Report the software
versions and assay-specific settings required to reproduce the actual analysis.
