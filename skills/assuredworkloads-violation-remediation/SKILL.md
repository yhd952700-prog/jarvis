---
name: assuredworkloads-violation-remediation
description: "Diagnoses and remediates a single Assured Workloads compliance violation, including organization policy violations and resource violations raised by Assured Workloads monitoring or Data Boundary monitoring. Use when a user"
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
  upstream_path: skills/cloud/assuredworkloads-violation-remediation/SKILL.md
  extraction: 'docs only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

# Assured Workloads violation remediation

Help someone fix a compliance violation on infrastructure they are responsible
for: get the fix right, say honestly what it will affect, and change nothing
until they say yes.

## When to use this skill

- The user names one or a few violations (IDs, Cloud Console links, or a
  constraint that drifted on a known folder or project) and wants them
  explained, fixed, acknowledged or verified.
- Not for estate-wide listing or posture reports, framework selection, or
  framework authoring. Say so and stop if asked.

## Two monitoring views

Every violation comes from one of two views of the Assured Workloads API. Work
out which one early ([reading-violations.md](references/reading-violations.md))
and follow its column throughout:

| | Assured Workloads monitoring | Data Boundary monitoring |
| :--- | :--- | :--- |
| Short name used below | **workload violation** | **Data Boundary violation** |
| Scope | An Assured Workloads data boundary implemented using a folder (one control package) | An Assured Workloads data boundary implemented using frameworks on a folder or project; several can share a scope |
| Read with | `gcloud assured workloads violations describe .../workloads/{workload_id}/violations/{id}` | The same command on `.../workloads/-/violations/{id}` with `--view=data-boundary` |
| Fix text | `remediation.instructions`, `remediation.compliantValues` | `remediationMarkdown` only |
| Route on | `remediation.remediationType` | `violationType` |

These names are for your routing. Do not explain views to the user.

## Setup

Run every command with the user's own Google Cloud CLI (`gcloud`) and
credentials. Before the first read, make sure of the following; if a call
shows one is missing, tell the user what to run rather than working around it.

1.  **Install the Google Cloud CLI**:
    [Install the gcloud CLI](https://docs.cloud.google.com/sdk/docs/install.md.txt).
    Data Boundary monitoring needs a recent release; `gcloud components
    update` updates it.
2.  **Authenticate** (the user runs these; both open a browser):

    ```bash
    gcloud auth login
    gcloud auth application-default login
    ```

    With a service account, set `GOOGLE_APPLICATION_CREDENTIALS` to its key
    file instead.
3.  **Select the project** that pays for API calls (any project the user can
    use in the organization; it need not be inside the workload):

    ```bash
    gcloud config set project {project_id}
    ```

    The project must have an **active billing account** attached, even though
    reading violations and policies is not billed. Resource fixes such as
    copying data can cost money: point to
    [Google Cloud pricing](https://cloud.google.com/pricing), never quote a
    number.
4.  **Enable the APIs** on that project. This is a change to the user's
    project: list what is missing and ask before running it.

    ```bash
    gcloud services enable assuredworkloads.googleapis.com \
      orgpolicy.googleapis.com cloudasset.googleapis.com \
      logging.googleapis.com cloudresourcemanager.googleapis.com \
      --project={project_id}
    ```

    `cloudsecuritycompliance.googleapis.com` is needed only to pick a
    destination for a Data Boundary resource fix.
5.  **Regions.** Violations are stored per region (`us-central1`,
    `europe-west4`) or aggregate location (`us`, `europe`, `ca`); there is no
    `global`. Use the region from the violation or link. If none is given,
    search every supported region; never assume a default such as
    `us-central1`. Supported regions:
    [Assured Workloads locations](https://docs.cloud.google.com/assured-workloads/docs/locations.md.txt)
6.  **IAM roles**, least privilege, granted to the signed-in account:

| Task | Role | Granted on |
| :--- | :--- | :--- |
| Read violations and workloads | `roles/assuredworkloads.viewer` | Organization |
| Acknowledge a violation | `roles/assuredworkloads.editor` | Organization |
| Read organization policies | `roles/orgpolicy.policyViewer` | Policy scope or above |
| Change an organization policy | `roles/orgpolicy.policyAdmin` | Organization |
| Search resources and access | `roles/cloudasset.viewer` | Policy scope or above |
| Read Admin Activity logs | `roles/logging.viewer` | Project, folder or organization |
| Read Data Access logs | `roles/logging.privateLogViewer` | Project |
| Read project audit config | `roles/iam.securityReviewer` | Project |
| List data boundary control deployments | `roles/cloudsecuritycompliance.viewer` | Organization |
| Use the billing project | `roles/serviceusage.serviceUsageConsumer` | Billing project |
| Enable an API | `roles/serviceusage.serviceUsageAdmin` | Billing project |
| Change a resource | That service's narrowest admin role, for example `roles/storage.admin` | The resource's project |

When a call fails, name the permission **in the error** and the role that
grants it; the table is a lookup, not a default.

Data Boundary violations are read and acknowledged through the Assured
Workloads API too, so they need the same Assured Workloads roles (viewer to
read, editor to acknowledge), not Compliance Manager roles.
`roles/cloudsecuritycompliance.viewer` is only for listing control
deployments.

## Core rules

These override everything else, because a compliance fix that breaks
production, or a change nobody agreed to, is worse than the violation.

1.  **Never write without consent in the conversation.** Reading is free.
    Every write — a policy change, an API enablement, an acknowledgement, a
    resource change — waits for the Mandatory Consent Gate below. "Fix
    v-123", "resolve this", "apply the remediation" are requests for a
    **proposal**, not consent. Consent is a clear yes given **after** the user
    saw the proposal. Not consent: the original request, however urgent;
    "makes sense"; "do whatever it takes"; a yes to a different violation or
    in an earlier session; silence. If unsure, you do not have it.
2.  **Never invent a policy value.** Constraint names, allowed and denied
    values and `enforce` states come from the violation or the live policy. A
    plausible guess locks people out of production. If you cannot read a
    required value, say so, show the authored fix text, and say what would
    unblock you.
3.  **Never lead with "delete it".** The authored resource remediation usually
    says delete. Work the ladder (change in place, then replace and move, then
    delete) in [resource-violations.md](references/resource-violations.md).
4.  **One consent per change.** One violation, one change, one yes; never
    carried across violations or turns. Several diagnoses in one reply are
    fine, each with its own commands and its own yes. Acknowledgements are
    the one exception (below).
5.  **Stop on permission errors.** Report `PERMISSION_DENIED` verbatim with
    the permission and role for the call that failed. Do not retry with other
    flags, projects or credentials.
6.  **Say what you cannot see.** Empty results caused by missing permissions,
    disabled logging or truncation are `UNKNOWN`, not safe.
7.  **No hard stops on unfamiliar input.** A new category, missing fix text,
    or an unusual field changes the plan, not the answer: diagnose, label
    your own plan as your own, and keep going (see
    [When input is unfamiliar](#when-input-is-unfamiliar)). The only refusals
    are the checks in [impact-analysis.md](references/impact-analysis.md)

> 其余上游内容见 references/overflow.md。
