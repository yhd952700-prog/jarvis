---
name: pathways-workload
description: "This skill provides comprehensive instructions, debugging playbooks, and helper utilities to troubleshoot Pathways on Cloud GKE workloads."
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
  upstream_path: skills/cloud/pathways-workload/SKILL.md
  extraction: 'docs only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

# Pathways on Cloud Workload Debugging Skill

This skill provides comprehensive instructions, debugging playbooks, and helper
utilities to troubleshoot Pathways on Cloud GKE workloads.

## Usage Attribution

**MUST READ**: Before executing any `gcloud`, REST API, or MCP command, you
MUST read and follow the instructions in
[Usage Attribution](references/attribution.md).

--------------------------------------------------------------------------------

## Overview

Pathways:
[Pathways on Cloud Introduction](https://docs.cloud.google.com/ai-hypercomputer/docs/workloads/pathways-on-cloud/pathways-intro)

### Understanding Initial Setup for JAX+Pathways on Cloud

A GKE cluster is required to use Pathways. We have instructions to create one
which utilize either 1\) a one click setup like XPK or 2\) a series of gcloud
commands here:
[https\://docs.cloud.google.com/ai-hypercomputer/docs/workloads/pathways-on-cloud/create-gke-cluster](https://docs.cloud.google.com/ai-hypercomputer/docs/workloads/pathways-on-cloud/create-gke-cluster)

Advanced customers have built custom infrastructure which rolls Pathways based
JobSets and cluster creation commands. To debug their infra issues, we may want
to ask them to share their jobset YAMLs with us (redacting their main container
definition is fine).

### Parsing Important Logs

How to determine if various Pathways components have started successfully

**IFRT Proxy Server (a.k.a Pathways Client) Ready**

```
IFRT proxy server started with status OK

Pathways worker Ready: Pathways Server serving on [::]:29001
```

**RM (Resource Manager) Ready and eventually all TPU slices are ready**

```
Pathways Server serving on [::]:29001
...
...
***<num slices>/<num slices> Pathways Slices Now Ready ***
```

**Individual Pathways worker (on a TPU host) Ready**

```
Pathways Server serving on [::]:29001
```

--------------------------------------------------------------------------------

## Step 1: Metadata & Configuration Gathering

Before initiating debugging, gather critical parameters to construct accurate
queries: 1. `project` 2. `cluster_name` 3. `location` 4. the workload name and
kind (see [Identifying the Workload](#identifying-the-workload)) 5. `namespace`
(default: `default`) 6. `issue_time` (UTC, when the failure was first noticed)

Always bound log queries in time. Use the window
`[issue_time - 30m, issue_time + 30m]`, i.e. pass
`--start_time="{start_time}" --duration=1h` to the debug_workload script, where
`{start_time}` is `issue_time - 30m` in RFC 3339 (e.g. `2026-10-22T11:10:00Z`).
Unbounded queries are slow and get truncated by `--limit`. Widen the window only
if the first error is not in it.

-   If the window contains more than one failure, report each with timestamps
    and say which one matches the user's symptom.
-   Report the root cause and the workaround separately. The root cause is the
    component that logged the earliest stall or error (for example the proxy,
    the RM or a worker). A configuration change that avoids that code path
    (a different checkpoint handler, flag or topology) is a workaround or a
    contributing factor: list it under the fix, not as the root cause.
-   Do not stop at the first plausible error. List the candidate causes, then
    confirm or rule out each one with a query, and classify every finding you
    report as one of the four classes below. This is in addition to the
    preflight, the crash sweep, the container walk of Step 3 and any matching
    special scenario of Step 4, not instead of them; when a scenario matches,
    follow its steps.
    -   **Root cause**: the earliest failure that explains the symptom and its
        timing.
    -   **Contributing**: makes the failure more likely or the recovery slower,
        but does not explain it alone.
    -   **Side effect**: caused by the root cause, e.g. restarts, lost
        connections, reconnect errors, or core dumps filling the node disk
        after crashes.
    -   **Noise**: errors that also occur in healthy periods, were retried
        successfully, or do not line up in time with the failure.
-   Rule out a cause only with a check that can see it: an empty result rules
    out only what that query matches (e.g. a kernel OOM search does not see
    kubelet evictions, and `--first_per_pod` skips lines). A query that timed
    out (`[timeout]`) or failed is incomplete, not clean: say so in the report.
-   When you compare with other runs (an earlier attempt, a sibling test that
    passed, or the same test on other days), use the comparison to narrow down
    which code path is affected, not as proof of the cause. A setting that
    differs in a passing run does not explain the failure if a Pathways
    component logged the stall or error.
-   End the report with the checks you ran and their result, so the user can
    repeat them: preflight, the actions or `gcloud logging read` queries you
    used (with their time window), pod events, and node OOMs. Include checks
    that failed or could not run (e.g. no log access) and say what to run
    instead.

> [!TIP]
>
> Always check the recent chat context or shared log queries from the user.
> Often, all five fields can be directly scraped from their console links or
> queries!

### Identifying the Workload

The debug_workload script finds the workload's logs by the object that created
its pods. Use the matching flag (the examples in this skill use
`--jobset_name`):

Workload kind                                 | Flag                     | Find it with
:-------------------------------------------- | :----------------------- | :-----------
JobSet (most training workloads, XPK)         | `--jobset_name=<name>`   | `kubectl get jobsets -n {namespace}`
Cluster Toolkit (`gcluster`) JobSet           | `--jobset_name=<name>`   | `kubectl get pods -n {namespace} -l gcluster.google.com/workload=<name>` (or `gcluster job list --status Failed`)
LeaderWorkerSet (e.g. Pathways inference)     | `--lws_name=<name>`      | `kubectl get leaderworkersets -n {namespace}`
Plain Job (not created by a JobSet)           | `--job_name=<name>`      | `kubectl get jobs -n {namespace} -l '!jobset.sigs.k8s.io/jobset-name'`
Anything else (bare pods, custom controllers) | `--pod_prefix=<prefix>`  | `kubectl get pods -n {namespace}`

For past incidents, list the pods that logged in the window and their owner
labels instead:

```bash
gcloud logging read 'resource.type="k8s_container"
  resource.labels.cluster_name="{cluster_name}"
  resource.labels.namespace_name="{namespace}"
  timestamp>="{start_time}" timestamp<="{end_time}"' \
  --project="{project}" --limit=10000 \
  --format='value(resource.labels.pod_name,labels."k8s-pod/jobset_sigs_k8s_io/jobset-name",labels."k8s-pod/leaderworkerset_sigs_k8s_io/name",labels."k8s-pod/batch_kubernetes_io/job-name")' \
  | sort -u
```

If parts of the workload run in different objects, query them together by
repeating `--workload=<kind>:<name>` (kinds: `jobset`, `lws`, `job`, `pod`).
For example, if the JAX client or the proxy runs in its own Job next to the
Pathways JobSet, debug both: `--workload=jobset:{jobset_name}
--workload=job:{client_job_name}`.

To see what else ran on the same nodes, run `scripts/debug_workload.py` with
`--action=neighbors --execute`. It lists every namespace/pod/container that
