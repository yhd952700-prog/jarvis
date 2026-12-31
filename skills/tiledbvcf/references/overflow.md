1,S2 -Ot --tsv-fields 'SAMPLE,CHR,POS,REF,ALT,F:GT' \
  --output-path variants.tsv
```

`--` protects positional paths from variable-length options such as
`--tiledb-config`. Check expected artifacts and sample counts as well as the exit
code: an invalid store command returned exit zero while printing an error in the
reviewed CLI. TSV fields use `F:GT` for FORMAT/GT and `I:DP` for INFO/DP.

## Cohort statistics and QC

```python
with tiledbvcf.Dataset(uri, cfg=cfg) as ds:
    stats = ds.read_variant_stats(regions=["chr1:1-100"], drop_ref=True)
    stats["vcf_pos"] = stats["pos"] + 1
    print(stats[["contig", "vcf_pos", "alleles", "ac", "an", "af"]])

qc = tiledbvcf.sample_qc(uri, samples=["S1"], config=config)
print(qc)
```

Statistics arrays are enabled by default at creation; older/disabled arrays may
not support these operations. `read_variant_stats` has no `samples` argument.
The older `read_allele_frequency(dataset_uri, region)` wrapper accepts a single
region and delegates to the deprecated singular argument; prefer the Dataset
method above. `sample_qc` uses `dataset_uri`, not `uri`, as its first argument.

The `ac`, `an`, and `af` values summarize the ingested cohort, not a selected
ancestry or query sample subset. A `read(samples=[...], set_af_filter=">0.6")`
filter still used cohort AF in the tested release. Compute subgroup frequencies
from correctly selected calls with explicit missingness, ploidy, callable-region,
and gVCF reference-block policies. Use an appropriate called-allele denominator,
not universally `2 * number_of_samples`; a missing VCF record is not proof of a
homozygous-reference call. QC metrics and sparse storage do not establish GWAS
readiness or scientific validity.

## Object storage and TileDB Cloud

Direct storage uses `s3://bucket/path`, `azure://container/path`, or
`gcs://bucket/path`, supported by the installed TileDB backend and its provider
credentials. This does not automatically distribute the computation. Use the
provider's credential chain or scoped configuration, and verify access to both
the dataset and source indexes. A TileDB Cloud token is distinct from bucket
credentials. Remote storage examples below are illustrative, source-verified,
and not authenticated end-to-end tests.

Install `tiledb-cloud==0.14.4` in a compatible environment. Its `life-sciences`
extra adds TileDB-SOMA, **not TileDB-VCF**. Supply `TILEDB_REST_TOKEN` through the
execution environment before importing the client; `TILEDB_REST_HOST` selects a
custom deployment if required. Do not embed tokens in code or print configuration.

```python
# Illustrative: requires an accessible registered cohort and a billing namespace.
import tiledb.cloud
import tiledb.cloud.vcf

cloud_cfg = tiledb.cloud.Config()
with tiledbvcf.Dataset("tiledb://my-namespace/cohort", tiledb_config=cloud_cfg) as ds:
    sample_names = ds.samples()

result = tiledb.cloud.vcf.read(
    dataset_uri="tiledb://my-namespace/cohort",
    config=cloud_cfg, attrs=["sample_name", "pos_start", "fmt_GT"],
    regions=["chr1:1-100"], samples=sample_names[:2],
    num_region_partitions=1, namespace="my-namespace", max_workers=2,
)
frame = result.to_pandas()  # read returns an Arrow table, not a DataFrame.
```

Distributed reads assemble an Arrow result and may use significant worker/client
memory. Bound the requested regions/samples and worker count; partitioning does
not make the final concatenated result memory-free. This is SDK task execution,
not a paginated VCF REST-list API.

```python
# Illustrative, mutating cloud job: use only for an authorized ingestion task.
submission = tiledb.cloud.vcf.ingest(
    dataset_uri="s3://my-bucket/cohort",
    sample_list_uri="s3://my-bucket/inputs/sample-uris.txt",
    namespace="my-namespace", acn="registered-storage-role",
    register_name="cohort", max_samples=2,
    ingest_resources={"cpu": "2", "memory": "4Gi"},
)
print(submission["graph_id"])
```

Use exactly one of `search_uri`, `sample_list_uri`, or `metadata_uri`; file-search
patterns apply to `search_uri`. Registration requires the access credential name
(`acn`). `vcf.ingest` submits asynchronously and returns
`{"status": "started", "graph_id": ...}`; track that graph to terminal success
and verify ingested samples before claiming completion. There is no released
`ingest_vcf_dataset(source=..., output=...)` API. Pricing, availability, security
controls, and deployment obligations require the current account/service terms.

## Official references

- [TileDB-VCF 0.40.3 release](https://github.com/TileDB-Inc/TileDB-VCF/releases/tag/0.40.3)
- [Dataset API](https://tiledb-inc.github.io/TileDB-VCF/documentation/reference/Dataset.html)
- [Ingestion](https://tiledb-inc.github.io/TileDB-VCF/documentation/how-to/ingest-samples.html)
- [Large queries](https://tiledb-inc.github.io/TileDB-VCF/documentation/how-to/handle-large-queries.html)
- [Cloud storage](https://tiledb-inc.github.io/TileDB-VCF/documentation/how-to/work-with-cloud-object-stores.html)
- [TileDB Cloud client release](https://pypi.org/project/tiledb-cloud/0.14.4/)
- [Verification details and known release issues](references/verification.md)
