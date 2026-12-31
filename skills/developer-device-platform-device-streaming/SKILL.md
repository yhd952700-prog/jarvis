---
name: developer-device-platform-device-streaming
description: "Developer Device Platform (DDP) is a Google fully managed, global infrastructure providing access to a wide variety of physical and virtual devices."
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
  upstream_path: skills/cloud/developer-device-platform-device-streaming/SKILL.md
  extraction: 'docs only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

# Developer Device Platform Device Streaming

Developer Device Platform (DDP) is a Google fully managed, global infrastructure
providing access to a wide variety of physical and virtual devices.

> [!WARNING] Developer Device Platform (DDP) is currently at Preview.

> [!IMPORTANT] For all devicerun and devicestreaming API operations (reserving,
> status checking, stopping/canceling, updating, or listing a session), always
> verify and use the exact instructions and curl commands provided in the linked
> reference `.md` files.

## Usage Attribution

**MUST READ**: Before executing any `gcloud`, REST API, or MCP command, you
MUST read and follow the instructions in
[Usage Attribution](references/attribution.md).

## Authentication & Setup

**CRITICAL**: Before running any requests, you MUST ensure the environment is
correctly initialized by following these steps. Do not install or update host
software without explicit user approval.

Before running any requests, verify that `gcloud`, `adb`, and `python3` are
installed:

```bash
gcloud --version
adb --version
python3 --version
```

If any prerequisite is missing, provide installation instructions rather than
installing silently:

*   `gcloud`:
    [Google Cloud CLI Installation Guide](https://docs.cloud.google.com/sdk/docs/install-sdk.md.txt)
*   `adb`:
    [Android SDK Platform-Tools](https://developer.android.com/tools/releases/platform-tools)
*   `python3`: [Python 3 downloads](https://www.python.org/downloads/)

1.  **Google Cloud Authentication**: Authenticate with your Google Cloud
    credentials and configure active Application Default Credentials (ADC) for
    the Developer Device Platform:

    ```bash
    gcloud auth login --no-browser
    gcloud auth application-default login --no-browser
    ```

2.  **Project Selection**: Use the active Google Cloud project, or set the one
    the user names (never hardcode a project or change it without asking):

    ```bash
    # Only if the user asks to select or switch projects:
    gcloud config set project {project_id}
    export PROJECT_ID=$(gcloud config get project)
    ```

3.  **Billing & IAM Roles**: Device Streaming sessions are billed to
    `${PROJECT_ID}`. Check that billing is enabled (if not, stop and inform the
    user):

    ```bash
    gcloud billing projects describe "${PROJECT_ID}" \
      --format="value(billingEnabled)"
    ```

    Required IAM roles on `${PROJECT_ID}`: `roles/devicestreaming.admin`,
    `roles/devicerun.viewer`, and `roles/serviceusage.serviceUsageConsumer`
    (plus `roles/serviceusage.serviceUsageAdmin` only when enabling APIs for
    the first time).

4.  **Enable APIs** (ask the user before enabling if not already enabled):

    ```bash
    gcloud services enable devicerun.googleapis.com devicestreaming.googleapis.com testing.googleapis.com --quiet
    ```

> [!NOTE] Cloud Testing API is needed for Device Streaming API during Preview.

5.  **Enable gcloud beta component**: First check whether `gcloud beta
    device-run` is available (`gcloud beta device-run devices list --help
    >/dev/null 2>&1`). If missing, **ask the user for explicit approval** before
    running:

    ```bash
    gcloud components install beta
    ```

6.  **Python Environment**: For instructions on setting up the Python virtual
    environment and installing dependencies from
    [scripts/requirements.txt](scripts/requirements.txt) (ask for user approval
    before creating `.venv` or installing packages), see
    [start_adb_forwarder.md].

> [!NOTE] Do not export an OAuth access token into the shell environment. The
> reference `.md` files pass the `Authorization` header to `curl` via stdin
> (`curl -K -`) so the token is not exposed to child processes or process
> listings.

## Listing Available Devices

To find the correct `modelCode` and `osVersion` to use when starting a session,
you can list the available devices:

1.  **List Models**: Run the following command to list available Android device
    models:

    ```bash
    gcloud beta device-run devices list
    ```

    Use the `ID` column to find the value for the `CATALOG_ID` parameter to
    describe a specific device (e.g., `shiba-36`).

2.  **Describe a Model**: Run the API request to get more details about a
    specific model (e.g., supportedProducts, resolution). Always rely on the
    exact curl command and instructions provided in [describe_device.md].

## Starting a Device Session

When the user asks to reserve or connect to a device:

1.  **Check Device Availability**:

    Look up `CATALOG_ID` of the device using `Listing Available Devices`
    instructions. Check the device availability of the `CATALOG_ID` by using the
    exact curl command and instructions provided in [describe_device.md]. The
    device MUST contain "deviceStreaming" in "supportedProducts" to be reserved.

    If no specific device is specified, use `CATALOG_ID=shiba-34` (Pixel 8 on
    SDK 34).

    If `OS_VERSION` was not specified by the user, ask the user to select a
    version from the device list (preferring the version with the highest
    availability {"available": "AVAILABILITY_HIGH" }).

    If `OS_VERSION` is unavailable for `deviceStreaming`, do not reserve one.
    Prompt the user for an alternative `OS_VERSION`.

2.  **Extract Parameters**:

    *   `model_id`: `modelCode` from device details. Required.
    *   `version_id`: `osVersion` from device details. Required.

3.  **Reserve Device**:

    **Rule**: **Explicit User Confirmation Required**. Reserving a device incurs
    billing charges and creates cloud resources (see
    [Developer Device Platform pricing](https://docs.cloud.google.com/developer-device-platform/pricing.md.txt)).
    The agent MUST ALWAYS warn the user explicitly about the billing costs that
    will be incurred on the active Google Cloud project (e.g., `${PROJECT_ID}`).
    You MUST STOP and ask for explicit approval before proceeding with any
    session creation commands.

    Then, run the API request with `model_id` and `version_id` to reserve the
    device. Always rely on the exact curl command and instructions provided in
    [reserve_device.md].

    Parse the response to get `session_name` (the session name, e.g.,
    `projects/${PROJECT_ID}/deviceSessions/session-xxxxxx`). If reservation
    fails, report the error.

4.  **Wait for Session to be Active**:

    While waiting for the device session to be provisioned, poll the session
    status until `"state"` is `"ACTIVE"`. See [session_status.md] for the exact
    curl command.

    Repeat this check every 5 seconds to prevent hitting API rate limit. If it
    does not become active within 2 minutes (typically under 1 minute), report
    failure and cancel the session. Once active, extract `expireTime` from the
    session JSON response and convert it to the user's local time in a
    human-readable format (e.g., "June 9, 2026 at 2:44 PM PDT").

> 其余上游内容见 references/overflow.md。
