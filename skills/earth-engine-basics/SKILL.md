---
name: earth-engine-basics
description: "This skill helps set up, diagnose, and resolve Earth Engine (EE) authentication and API initialization issues for command line and agentic workflows."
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
  upstream_path: skills/cloud/earth-engine-basics/SKILL.md
  extraction: 'docs only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

# Earth Engine Basics

This skill helps set up, diagnose, and resolve Earth Engine (EE) authentication
and API initialization issues for command line and agentic workflows.

## Usage Attribution

**MUST READ**: Before executing any `gcloud`, REST API, or MCP command, you
MUST read and follow the instructions in
[Usage Attribution](references/attribution.md).

## Prerequisites

1.  **Python 3.11+ with the Earth Engine client library**: Install
    `earthengine-api` and `google-auth`, preferably in a virtual environment.
    Ask the user before installing anything, because installation modifies
    their environment:

    ```bash
    python3 -m venv .venv
    .venv/bin/pip install "earthengine-api>=1.7,<2" "google-auth>=2,<3"
    ```

    If the user's project already manages dependencies another way (for
    example Poetry or conda), use that instead.
2.  **Google Cloud CLI (`gcloud`)**: Recommended for creating Application
    Default Credentials (ADC). If it is missing, point the user to
    https://docs.cloud.google.com/sdk/docs/install-sdk.md rather than
    installing it yourself. Users who only need Earth Engine can use
    `earthengine authenticate` (installed with `earthengine-api`) instead.
3.  **Google Cloud Project**: An active Google Cloud project registered for
    Earth Engine with the Earth Engine API enabled. Commercial use requires an
    active Cloud Billing account on the project; noncommercial use is free for
    eligible users but still requires registration (see
    [Rule 2](#2-user-registration-required)).
4.  **IAM roles**: The user or service account needs
    `roles/serviceusage.serviceUsageConsumer` and `roles/earthengine.viewer`
    (or `roles/earthengine.writer` to create assets) on the project. Project
    Owners and Editors already have these permissions.

## Core Rules

### 1. Supported Authentication Workflows

This skill prefers Application Default Credentials (ADC) from `gcloud`. Without
`gcloud`, `earthengine authenticate` stores Earth Engine credentials instead;
`ee.Initialize()` finds either. Attached service accounts also work through
ADC but need an explicit `project=`, and key files need
`ee.ServiceAccountCredentials` (see
[Service Accounts](references/service-accounts.md)). Choose the credential
source by where the code runs:

| Where code runs | Credential source |
| --- | --- |
| Local machine or agent terminal (default) | User ADC: `gcloud auth application-default login` (without `gcloud`: `earthengine authenticate`) |
| Cloud Run, Compute Engine, GKE, CI | Service account attached to the resource; see [Service Accounts](references/service-accounts.md) |
| Colab or Jupyter notebook | `ee.Authenticate()` followed by `ee.Initialize(project=...)` |

-   You MUST NOT call `ee.Authenticate()` in scripts you run or in unattended
    code. It starts an interactive browser or code-paste flow that blocks a
    non-interactive shell, even when valid `gcloud` ADC already exists. It is
    appropriate only in notebooks.
-   You MUST NOT run `gcloud auth application-default login` or
    `earthengine authenticate` on the user's behalf unless they ask. Both open
    a browser and require the user to sign in, so give them the command to run
    instead.
-   You MUST NOT ask the user to create or download service account keys for
    local development. Long-lived keys are a security risk; user ADC is the
    right credential on a workstation.
-   You MUST NOT ask the user for a project ID up front; resolve it from the
    stored credentials (or the service account's project). The initialization
    check prints the exact command to set one if it is missing.
-   The default ADC scope (`cloud-platform`) is enough for Earth Engine. If a
    Drive operation fails with an insufficient-scope error, have the user
    re-run the login with
    `--scopes=https://www.googleapis.com/auth/cloud-platform,https://www.googleapis.com/auth/drive`.
-   Run Earth Engine scripts with the Python interpreter from the environment
    where `earthengine-api` is installed (for example `.venv/bin/python`).

Before you run Earth Engine code yourself, run the robust wrapper in
[`scripts/initialize_ee.py`](scripts/initialize_ee.py). It checks the same
credentials `ee.Initialize()` uses and provides the exact terminal commands
needed to fix missing credentials, projects, API enablement, IAM roles, or
registration:

```bash
# <python>: the interpreter where earthengine-api is installed
<python> scripts/initialize_ee.py            # Uses the stored default project
<python> scripts/initialize_ee.py --project {project_id}
```

Do not read the script's source; run it, and its output states the problem and
the fix. If the user only asks a question or wants code written, don't run it
either (see [Rule 3](#3-proactive-pre-verification)).

Scripts you run can import `initialize_ee()` from it. In code you write for the
user, initialize directly; `ee.Initialize()` finds the stored credentials and
default project:

```python
import ee

ee.Initialize(project="{project_id}")  # Or ee.Initialize() to use the stored default project
```

### 2. User Registration Required

-   **Interactive Registration Required**: Registration and Terms of Service
    acceptance must be completed directly by the user in a browser on the
    Earth Engine registration page in the Cloud Console. The Earth Engine
    backend enforces this requirement, and there is no programmatic CLI bypass.
-   **No Workaround Anti-Patterns**:
    -   Do NOT attempt `ee.Authenticate()`; new credentials cannot complete
        registration.
    -   Do NOT ask the user to generate or download Service Account keys.
-   **Clean User Handoff**: If registration is missing, output the direct
    registration URL
    (`https://console.cloud.google.com/earth-engine/configuration/manage-registration?project={project_id}`)
    and the distinction between noncommercial and commercial use, halt
    execution cleanly, and ask the user to confirm once registered.
    -   Noncommercial and research use (academic, research, education,
        nonprofit) is free of charge for eligible users:
        https://earthengine.google.com/noncommercial
    -   Commercial and operational use is a paid Google Cloud service that
        requires active Cloud Billing: https://earthengine.google.com/commercial
-   **Resume on Confirmation**: Once the user replies that registration is
    complete, re-run `scripts/initialize_ee.py` to verify access and resume
    the original task immediately.

### 3. Proactive Pre-Verification

> 其余上游内容见 references/overflow.md。
