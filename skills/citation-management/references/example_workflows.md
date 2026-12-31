# Example Workflows

Four end-to-end worked examples: building a bibliography for a paper, converting a
list of DOIs, cleaning an existing BibTeX file, and finding and citing seminal papers.

## Example Workflows

### Example 1: Building a Bibliography for a Paper

```bash
# Step 1: Find key papers on your topic
  --year-start 2017 \
  --limit 50 \
  --output transformers_gs.json

  --date-start 2020 \
  --limit 50 \
  --output medical_dl_pm.json

# Step 2: Extract metadata from search results
  --input transformers_gs.json \
  --output transformers.bib

  --input medical_dl_pm.json \
  --output medical.bib

# Step 3: Add specific papers you already know

# Step 4: Combine all BibTeX files
cat transformers.bib medical.bib specific.bib > combined.bib

# Step 5: Format and deduplicate
  --deduplicate \
  --sort year \
  --descending \
  --output formatted.bib

# Step 6: Validate
  --report validation.json

# Step 7: Review any issues
cat validation.json | grep -A 3 '"errors"'

# Step 8: Use in LaTeX
# \bibliography{final_references}
```

### Example 2: Converting a List of DOIs

```bash
# You have a text file with DOIs (one per line)
# dois.txt contains:
# 10.1038/s41586-021-03819-2
# 10.1126/science.aam9317
# 10.1016/j.cell.2023.01.001

# Convert all to BibTeX

# Validate the result
```

### Example 3: Cleaning an Existing BibTeX File

```bash
# You have a messy BibTeX file from various sources
# Clean it up systematically

# Step 1: Format and standardize
  --output step1_formatted.bib

# Step 2: Remove duplicates
  --deduplicate \
  --output step2_deduplicated.bib

# Step 3: Check what is still wrong before sorting
  --report step3_validation.json

# Step 4: Sort by year
  --sort year \
  --descending \
  --output clean_references.bib

# Step 5: Final validation report
  --report final_validation.json \
  --verbose

# Review report
cat final_validation.json
```

### Example 4: Finding and Citing Seminal Papers

```bash
# Find highly cited papers on a topic
  --year-start 2020 \
  --year-end 2024 \
  --sort-by citations \
  --limit 20 \
  --output alphafold_seminal.json

# Sort within the retrieved sample; this is not a global most-cited ranking
# (the script includes citation counts in JSON)

# Convert to BibTeX
  --input alphafold_seminal.json \
  --output alphafold_refs.bib

# Verify the selected records and their metadata before citing them
```