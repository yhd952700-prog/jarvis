---
name: graph-flow-gnn
description: "Graph Flow (`import dgf`, also called Distributed Graph Flow or DGF) is an open-source JAX library to train Graph Neural Networks on relational and temporal data. Start with the **simple API** (`dgf.l"
version: 1.0.0
author: Google
license: Apache-2.0
source_tier: third_party
category: cloud
capabilities: []
allowed-tools: []
metadata:
  upstream_repo: "google/skills"
  upstream_snapshot: "2026-12-30"
  upstream_commit: "a1997c6750fd9130f05c22ec68b7e0afff743cf4"
  upstream_path: skills/cloud/graph-flow-gnn/SKILL.md
  extraction: 'docs only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

# Graph Neural Networks with Graph Flow (dgf)

Graph Flow (`import dgf`, also called Distributed Graph Flow or DGF) is an
open-source JAX library to train Graph Neural Networks on relational and
temporal data. Start with the **simple API** (`dgf.learning.train_node_model`,
`dgf.learning.train_link_model`): it handles neighbor sampling, batch padding,
feature normalization, training, early stopping, and HTML diagnostics. When the
data lives in several tables linked by keys (often with timestamps), model it as
one graph (tables become nodesets, foreign keys become edgesets) rather than
flattening it into a single feature table.

## Usage Attribution

**MUST READ**: Before executing any `gcloud`, REST API, or MCP command, you MUST
read and follow the instructions in
[Usage Attribution](references/attribution.md).

## Setup

Never install packages or change the host without explicit user approval,
because unrequested changes can break an existing Python environment. Give the
user copy-ready commands instead:

```bash
pip install -U "dgf>=0.2.0,<0.3.0"
```

`dgf` needs Python 3.11 or later and runs on CPU out of the box. To train on a
GPU, install a CUDA-enabled JAX build (see the
[JAX installation guide](https://docs.jax.dev/en/latest/installation.html)). On
CPU, pass a small `num_train_steps` (100 to 500) for smoke tests and tell the
user the model is under-trained.

## Google Cloud data

`dgf` runs locally and needs no Google Cloud resource. Before reading a
BigQuery or Spanner property graph, or reading or writing graphs on Cloud
Storage (`gs://` paths work in `dgf.io.read_graph` and `dgf.io.write_graph`),
follow the prerequisites in the
[Google Cloud graph guide](references/cloud_graphs.md): project, billing,
authentication, APIs, Identity and Access Management (IAM) roles, and cleanup.
For use-case fit, data discovery, readiness audits, and Dataflow pipelines, use
the `google-cloud-solution-graph-ml` skill.

## Choosing the entry point

Scenario                                                | Entry point
------------------------------------------------------- | -----------
Predict a node class or a continuous node target        | `dgf.learning.train_node_model` ([Node prediction](#node-prediction))
Predict edges, recommendations, or two-tower embeddings | `dgf.learning.train_link_model` ([Link prediction](#link-prediction))
Snapshots, event logs, timestamps, or timeseries        | One temporal graph and `time_aware=True` ([Temporal graphs](#temporal-graphs))
Data in a BigQuery or Spanner property graph            | `dgf.io.read_bigquery_graph`, `dgf.io.read_spanner_graph` ([BigQuery and Spanner graph guide](references/cloud_graphs.md))
Graph too large for one machine                         | Pre-sampled subgraph files ([Large graphs](#large-graphs))
Custom architecture, loss, or training loop             | `dgf.sampling`, `dgf.transform`, `dgf.jax.layers` ([advanced API tutorial](https://google.github.io/distributed_graph_flow/tutorial/getting_started_advanced_api/))
Complete runnable script from CSV files                 | [script template](references/script_template.md)

## Data model: `GraphSchema` and `InMemoryGraph`

`dgf` is **schema-driven**: every function taking `(graph, schema)` only reads
the nodesets, edgesets, and features declared in `schema`. Deleting a feature
from `copy.deepcopy(schema)` excludes it from training and validation without
touching the NumPy arrays in `graph`.

### Loading a graph

-   **Graph directory on disk** (`schema.json`, `metadata.json`, `nodesets/`,
    `edgesets/`): load with `graph, schema = dgf.io.read_graph(path)` and save
    with `dgf.io.write_graph(graph, schema, path)`. `read_graph` does not
    validate. To load only part of a large graph, pass
    `schema_filter=dgf.data.GraphSchemaFilter(...)` or `override_schema=...`,
    which filter before anything is read into memory;
    `dgf.transform.filter_graph` only trims a graph that is already loaded.
-   **Graph snapshots dataset on disk:**
    `dgf.io.read_graph_snapshots_as_temporal_graph(path)` after
    `dgf.validate.validate_snapshots(path)`.
-   **BigQuery or Spanner property graph:** `dgf.io.read_bigquery_graph` and
    `dgf.io.read_spanner_graph` return a raw graph: semantics are `UNKNOWN`,
    creation times are not marked, and `NULL` values become defaults. Follow
    the [BigQuery and Spanner graph guide](references/cloud_graphs.md) before
    validating or training.
-   **One table:** `dgf.transform.table2graph(table)` turns a DataFrame or a
    dict of arrays into a single-nodeset graph without edges.
-   **Example datasets:** `dgf.io.fetch_ogb_graph("arxiv")` downloads a public
    benchmark graph for experiments.

### Building a graph in Python

Keep raw entity IDs in each nodeset's `PRIMARY_ID` feature (for example `#id`),
and store **0-based row positions** (`0..num_nodes-1`) of the source and target
nodes in `InMemoryEdgeSet.adjacency` (shape `(2, num_edges)`, `int64`), never
raw IDs. `BYTES` features are `np.bytes_` arrays (encode strings; do not use
Unicode or `object` arrays):

```python
import dgf
import numpy as np

F, S = dgf.data.FeatureFormat, dgf.data.FeatureSemantic

schema = dgf.data.GraphSchema(
    node_sets={
        "paper": dgf.data.NodeSchema(features={
            "#id": dgf.data.FeatureSchema(F.BYTES, S.PRIMARY_ID),
            "pages": dgf.data.FeatureSchema(F.FLOAT_32, S.NUMERICAL),
            "venue": dgf.data.FeatureSchema(F.BYTES, S.CATEGORICAL),
            "topic": dgf.data.FeatureSchema(F.INTEGER_64, S.CATEGORICAL),
        }),
    },
    edge_sets={"cites": dgf.data.EdgeSchema(source="paper", target="paper")},
)
graph = dgf.data.InMemoryGraph(
    node_sets={
        "paper": dgf.data.InMemoryNodeSet(
            num_nodes=num_papers,
            features={
                "#id": np.array([p.encode() for p in paper_ids]),
                "pages": np.asarray(pages, dtype=np.float32),
                "venue": np.array([v.encode() for v in venues]),
                "topic": np.asarray(topics, dtype=np.int64),
            },
        ),
    },
    edge_sets={
        "cites": dgf.data.InMemoryEdgeSet(
            adjacency=np.asarray([src_idxs, dst_idxs], np.int64).reshape(2, -1),
            features={},
        ),
    },
)
dgf.analyse.print_schema(schema)
dgf.validate.validate_graph(graph, schema)
```

Run `dgf.analyse.print_schema(schema)` and
`dgf.validate.validate_graph(graph, schema)` on the graph *as provided*, before
changing anything. `validate_graph` raises on errors and on warnings by default.
In a repair script, catch or log the expected failure on the broken input
instead of aborting before the fix, then validate again after every fix without
passing `raise_on_warning=False`, because silenced warnings hide the defects the
repair is meant to remove.

### Feature semantics and graph hygiene

Keep raw columns as separate named features (do not one-hot, standardize, or
concatenate them into one matrix yourself): the semantic of each feature tells
`dgf` how to normalize and embed it.

Column role                         | Format and semantic                      | Rules
----------------------------------- | ---------------------------------------- | -----
