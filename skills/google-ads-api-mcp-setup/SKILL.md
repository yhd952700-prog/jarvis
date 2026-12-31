---
name: google-ads-api-mcp-setup
description: "This skill guides developers through installing, authenticating, and integrating the official open-source **[Google Ads Model Context Protocol (MCP) Server](https://github.com/googleads/google-ads-mcp"
version: 1.0.0
author: Google
license: Apache-2.0
source_tier: third_party
category: ads
capabilities: []
allowed-tools: []
metadata:
  upstream_repo: "google/skills"
  upstream_snapshot: "2026-12-30"
  upstream_commit: "a1997c6750fd9130f05c22ec68b7e0afff743cf4"
  upstream_path: skills/ads/google-ads-api-mcp-setup/SKILL.md
  extraction: 'docs only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---
# Google Ads API MCP Server Installation

This skill guides developers through installing, authenticating, and
integrating the official open-source **[Google Ads Model Context Protocol (MCP)
Server](https://github.com/googleads/google-ads-mcp)** (`google-ads-mcp`)
locally over `stdio` or remotely on Cloud Run over `streamable-http`.

## System Requirements & Compatibility (Agent Action: State Prerequisites)

When answering questions about installing or setting up the MCP server, you
**MUST** explicitly state that **Python 3.10+** and **`pipx`** are required
prerequisites (plus the [Google Cloud CLI (`gcloud`
CLI)](https://docs.cloud.google.com/sdk/docs/install-sdk.md) to generate
user Application Default Credentials for local `stdio` mode, and outbound HTTPS
access to `googleads.googleapis.com` and PyPI).

## Prerequisites: Google Cloud Project & Authentication Mode

> [!WARNING]
> **Google Cloud Project Access Level:** The server requires a Google Cloud
> project with the Google Ads API enabled. Enabling the API grants **Test
> access** (test accounts only). To access production accounts, the project
> owning your OAuth client or service account must hold **Explorer**,
> **Basic**, or **Standard** access on the [Google Ads API Overview
> page](https://console.cloud.google.com/google/ads-apis/overview); otherwise
> production calls fail with
> `AuthorizationError.CLOUD_PROJECT_NOT_APPROVED_FOR_PRODUCTION`. Developer
> tokens (`GOOGLE_ADS_DEVELOPER_TOKEN`) were sunset on September 9, 2026 and
> are not used.
>
> If the user does not yet have an API-enabled Google Cloud project or an
> OAuth 2.0 client JSON file, transition to the **`google-ads-api-quickstart`**
> skill first to create them, then return here.

Choose the authentication model that matches the deployment mode:

*   **Local `stdio` mode (recommended for single-user desktop/IDE setups):**
    Uses **Application Default Credentials (ADC)** via `google.auth.default()`
    with the `https://www.googleapis.com/auth/adwords` scope (user OAuth ADC
    from `gcloud auth application-default login` or a service account), plus
    `GOOGLE_CLOUD_PROJECT` and optional `GOOGLE_ADS_LOGIN_CUSTOMER_ID`.
*   **Remote `streamable-http` mode (Cloud Run / shared service):** Uses
    FastMCP's OAuth 2.0 proxy with a **Web application** OAuth client
    (`GOOGLE_ADS_MCP_OAUTH_CLIENT_ID` and
    `GOOGLE_ADS_MCP_OAUTH_CLIENT_SECRET`).

> [!IMPORTANT]
> **Do NOT use legacy client-library env vars:** `google-ads-mcp` ignores
> `GOOGLE_ADS_CLIENT_ID`, `GOOGLE_ADS_CLIENT_SECRET`,
> `GOOGLE_ADS_REFRESH_TOKEN`, and `GOOGLE_PROJECT_ID`.
> `GOOGLE_ADS_DEVELOPER_TOKEN` was sunset on September 9, 2026 and is not used
> by the API—do not set any of them. Local `stdio` authentication reads ADC
> (`GOOGLE_APPLICATION_CREDENTIALS` or default `gcloud` CLI ADC) and
> `GOOGLE_CLOUD_PROJECT`.

## Step 1: Prepare Credentials (Local `stdio` Mode)

1.  **Generate User ADC with the Google Ads Scope:** Run the `gcloud` CLI with
    an OAuth 2.0 **Desktop app** (`"installed"`) client secret JSON file from
    the API-enabled Google Cloud project (Web application JSON files are
    rejected):

    ```bash
    gcloud auth application-default login \
      --scopes=https://www.googleapis.com/auth/adwords,https://www.googleapis.com/auth/cloud-platform \
      --client-id-file=PATH_TO_CLIENT_SECRET_JSON
    ```

    Copy the saved file path printed as `Credentials saved to file:
    [PATH_TO_CREDENTIALS_JSON]` (typically
    `~/.config/gcloud/application_default_credentials.json` on Linux/macOS; see
    the [Application Default Credentials
    guide](https://docs.cloud.google.com/docs/authentication/application-default-credentials.md)).
    Run `gcloud auth application-default set-quota-project PROJECT_ID` (or set
    `GOOGLE_CLOUD_QUOTA_PROJECT`) if `quota_project_id` is missing or wrong.

    *Service account alternative:* Add the service account email as a user in
    Google Ads (**Admin > Access and security > Users**) to avoid
    `USER_PERMISSION_DENIED`, then point `GOOGLE_APPLICATION_CREDENTIALS` to a
    service account key JSON file or run `gcloud auth application-default login
    --impersonate-service-account=SERVICE_ACCOUNT_EMAIL` (omit
    `--client-id-file`).

2.  **Verify Account IDs:**
    *   **Client Customer ID:** 10 digits, **no hyphens** (e.g., `1234567890`,
        not `123-456-7890`).
    *   **Login Customer ID (Optional; required for Manager Account / MCC
        hierarchies):** 10-digit Manager Account ID, **no hyphens**
        (`GOOGLE_ADS_LOGIN_CUSTOMER_ID`).

## Step 2: Install Prerequisites (Python 3.10+ & `pipx`)

Verify prerequisites before proposing installation commands:

1.  Check Python version: `python3 --version` (must be `3.10+`).
2.  Check `pipx`: `pipx --version`.

If `pipx` is missing, propose the OS-appropriate install command:

*   **macOS:** `brew install pipx && pipx ensurepath` (or `pip install pipx &&
    pipx ensurepath`)
*   **Windows (PowerShell):** `scoop install pipx` (or `pip install pipx &&
    pipx ensurepath`)
*   **Linux (Ubuntu/Debian):** `sudo apt install pipx && pipx ensurepath`

After running `pipx ensurepath`, instruct the user to restart their terminal or
reload their shell profile before proceeding to Step 3.

## Step 3: Install and Verify the Google Ads MCP Server

By default, install the stable release from PyPI. Only install from GitHub if
the user explicitly requests the development version:

```bash
# Stable release from PyPI (default)
pipx install google-ads-mcp

# Development version from GitHub (only if explicitly requested)
pipx install git+https://github.com/googleads/google-ads-mcp.git
```

### Verification Phase (Do NOT Run `--help`)

> [!CAUTION]
> **Never run `google-ads-mcp --help` to verify installation.** The server
> entrypoint parses no CLI flags; invoking `google-ads-mcp --help` immediately
> starts the `stdio` MCP server and blocks indefinitely waiting on `stdin`.

Verify installation non-blockingly instead:

```bash
# macOS / Linux
pipx list
which google-ads-mcp
```

```powershell
# Windows (PowerShell)
pipx list
Get-Command google-ads-mcp
```

Confirm `google-ads-mcp` appears in `pipx list`. If `which google-ads-mcp` (or
`Get-Command google-ads-mcp` on Windows) returns nothing, check
`~/.local/bin/google-ads-mcp` on macOS/Linux (`ls
~/.local/bin/google-ads-mcp`) and reload your shell configuration (`source
~/.bashrc` or `source ~/.zshrc`), or restart your terminal/PowerShell session so
the `pipx` bin directory is on `PATH`.

### Communication Protocol: Stdio Transport

> [!IMPORTANT]
> **Mandatory Agent Directive (Installation & Protocol Checklist):**
> When a user asks how to install, download, or set up the official Google Ads
> MCP server, your response **MUST** systematically include all of the
> following:
> 1. [ ] **State Prerequisites:** Explicitly state that **Python 3.10+** and
>    **`pipx`** are required prerequisites.
> 2. [ ] **Provide Official Install Command:** Direct the developer to install
>    the official `google-ads-mcp` package using `pipx install google-ads-mcp`.
>    Do not suggest third-party unvetted servers.
> 3. [ ] **Explain Stdio Transport:** Explicitly state that the MCP server
>    communicates via the **Model Context Protocol (MCP)** using **standard
