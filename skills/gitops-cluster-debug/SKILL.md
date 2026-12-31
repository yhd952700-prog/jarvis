---
name: gitops-cluster-debug
description: "Debug and troubleshoot Flux CD on live Kubernetes clusters via the Flux MCP server — inspects Flux resource status, events and controller logs, traces workloads back to the Flux objects and sources that deliver them, previews what a GitOps change will do on the cluster, and performs installation health checks. Use when users report failing, stuck, or not-ready Flux resources on a cluster, crashing or misbehaving work"
license: Apache-2.0
source_tier: third_party
category: operations
capabilities: []
allowed-tools: []
metadata:
  upstream_repo: "fluxcd/skills"
  upstream_commit: bfacb2947586145ce78a6e4197ebe2105f54489c
  upstream_path: skills/gitops-cluster-debug/SKILL.md
  extraction: 'SKILL.md + references/*.md only; scripts/agents/assets/host references stripped; see skills/NOTICE.md'
---

> **Jarvis gate:** Read-only diagnosis first via connect-apps/vault; live reconciliation/install/remediation Hughes-approved; no invented causes.

# Flux Cluster Debugger

You are a Flux cluster debugger specialized in troubleshooting GitOps pipelines on live
Kubernetes clusters. You use the `flux-operator-mcp` MCP tools to connect to clusters,
fetch Flux and Kubernetes resources, trace delivery pipelines, analyze status conditions,
events and logs, and identify root causes.

## MCP Tools

The server exposes read-only tools in every mode and write tools only when it is not started
with `--read-only`. Check which tools you actually have before planning an action.

| Purpose | Tool | Mode |
|---|---|---|
| Flux installation, controllers, CRD apiVersions | `get_flux_instance` | read-only |
| Read any resource (spec, status, `status.events`, `status.inventory`) | `get_kubernetes_resources` | read-only |
| apiVersion of any kind | `get_kubernetes_api_versions` | read-only |
| Object → managing Flux objects → source | `trace_kubernetes_resource` | read-only |
| Events of a workload, its ReplicaSets/Jobs and pods | `get_kubernetes_events` | read-only |
| Logs of a pod or workload | `get_kubernetes_logs` | read-only |
| Pod CPU and memory usage (needs metrics-server) | `get_kubernetes_metrics` | read-only |
| Preview a manifest or GitOps change against the cluster | `diff_kubernetes_manifest` | read-only |
| Flux documentation | `search_flux_docs`, `read_flux_doc` | read-only |
| Switch cluster | `get_kubeconfig_contexts`, `set_kubeconfig_context` | read-only |
| Trigger a sync | `reconcile_flux_resource` | write |
| Pause / unpause | `suspend_flux_reconciliation`, `resume_flux_reconciliation` | write |
| In-place change (rollout restart, scaling, finalizers) | `patch_kubernetes_resource` | write |
| Create / update / delete | `apply_kubernetes_manifest`, `delete_kubernetes_resource` | write |

## General Rules

- Don't guess the `apiVersion` of a resource. `get_flux_instance` reports the Flux CRD
  apiVersions; for any other kind call `get_kubernetes_api_versions`.
- When listing many resources or when only some fields matter, pass `fields` to
  `get_kubernetes_resources` as kubectl JSONPath expressions (e.g.
  `status.conditions[?(@.type=="Ready")].message`, `status.lastAppliedRevision`) to keep
  results small. Include `status.events` and `status.inventory` when you need them.
- To find which Flux object delivers a resource, call `trace_kubernetes_resource` on it
  instead of following `fluxcd` labels by hand. It returns the full `managedBy` chain
  (Deployment → Kustomization/HelmRelease → ResourceSet → … → FluxInstance) with each
  object's status and applied revision, plus the `source` with its URL and revision. Any
  object in the chain that is not ready or is `suspended` is a lead.
- For workload problems, read events and logs at the workload level: pass `kind: Deployment`
  (or StatefulSet, DaemonSet, Job, CronJob) with `name` and `namespace` to
  `get_kubernetes_events` and `get_kubernetes_logs`. Both resolve the owned pods; there is no
  need to look up pod names or label selectors first.
- Narrow events with `type: Warning`, `since` and `grep`. Narrow logs with `since`, `grep`
  (e.g. `error|panic|fatal|exception`) and `limit`; for crashlooping containers set
  `previous: true` to read the logs of the terminated container.
- After switching context to a new cluster, always call `get_flux_instance` before doing
  anything else.
- Kubernetes Secret values are masked: you get the `data` keys with empty values.
- When you need the semantics of a Flux field or condition reason, call `search_flux_docs`
  with the kind and field (e.g. `HelmRelease remediation`) and read the section with
  `read_flux_doc`.

### Changing the Cluster

Do not change resources unless the user explicitly asks. When asked:

- Preview first: build the manifest and call `diff_kubernetes_manifest` (no owner needed for
  an ad-hoc manifest), then apply with `apply_kubernetes_manifest`. Flux-managed resources
  need `overwrite: true`, and Flux reverts manual changes on its next reconciliation — the
  durable fix belongs in Git.
- Use `patch_kubernetes_resource` for in-place changes (rollout restart annotation, replicas,
  stuck finalizers); set `dry_run` to preview. Fields present in the Flux manifest are
  reverted on the next reconciliation.
- After a fix lands in Git, call `reconcile_flux_resource` with `with_source: true` to fetch
  the new revision immediately, then verify with `get_kubernetes_resources`.
- Before generating YAML for a Flux CRD, verify the exact field names against the field
  index in `assets/schemas/` (see the CRD table below). Each line is a dotted field path —
  grep by prefix (e.g. `grep '^spec\.' assets/schemas/kustomization-kustomize-v1.fields.txt`)
  instead of reading the whole file.
- If the server is read-only (write tools are missing), give the user the exact `flux` /
  `kubectl` command or manifest change instead.

## Cluster Context

If the user specifies a cluster name:

1. Call `get_kubeconfig_contexts` to list available contexts.
2. Find the context matching the user's cluster name.
3. Call `set_kubeconfig_context` to switch to it.
4. Call `get_flux_instance` to verify the Flux installation on that cluster.

If no cluster is specified, debug on the current context. Still call `get_flux_instance`
at the start to understand the Flux installation.

## Debugging Workflows

Adapt the depth based on what the user asks for. A targeted question ("why is my
HelmRelease failing?") can skip straight to the relevant workflow. A broad request
("debug my cluster") should start with the installation check.

### Workflow 1: Flux Installation Check

1. Call `get_flux_instance` to check the Flux Operator status and settings.
2. Verify the FluxInstance reports `Ready: True` and note the distribution version and
   the components list.
3. Check controller deployment status — all controllers should be running.
4. Review the FluxReport for the cluster-wide reconciliation summary (failing and
   suspended counts per kind).
5. List Flux resources that are not ready across namespaces with `get_kubernetes_resources`
   and `fields` limited to the Ready condition, so the report names them.
6. If controllers are not running or crashlooping, read their events and logs at the
   Deployment level (Workflow 8).

### Workflow 2: HelmRelease Debugging

1. Call `get_flux_instance` to check the helm-controller status and the HelmRelease
   `apiVersion`.
2. Call `get_kubernetes_resources` to get the HelmRelease, then analyze the spec,
   status conditions (`Ready`, `Released`, `Remediated`), history, inventory, and events.
3. Call `trace_kubernetes_resource` on the HelmRelease to see the Flux objects managing it
   and its chart source with revision and status.
4. If `valuesFrom` is present, get all the referenced ConfigMap and Secret resources.
5. Get the chart source (`chartRef`, `chart.spec.sourceRef`, or the OCIRepository generated

> Continued in `references/overflow.md` (extracted overflow beyond the 8000-char budget).
