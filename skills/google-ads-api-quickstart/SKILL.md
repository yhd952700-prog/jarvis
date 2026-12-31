---
name: google-ads-api-quickstart
description: "1. **Official Client Libraries:** Python, Java, .NET, PHP, Ruby, or Perl. 2. **Direct REST:** Raw HTTP REST requests."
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
  upstream_path: skills/ads/google-ads-api-quickstart/SKILL.md
  extraction: 'docs only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---
# Google Ads API Quickstart
This skill guides you from absolute zero to running your first successful request to retrieve campaigns.

## Supported Tracks
You can choose to use this skill with:

1. **Official Client Libraries:** Python, Java, .NET, PHP, Ruby, or Perl.
2. **Direct REST:** Raw HTTP REST requests.

---

## Crucial Requirement: Dynamic Version Resolution & Runtime Resolution

> [!IMPORTANT]
> To ensure the integration is secure, stable, and up-to-date, you must resolve all API and runtime versions dynamically. Do not rely on hardcoded defaults.

### Strict Constraints:

*   **DO NOT Hardcode:** Never use hardcoded Google Ads API versions (e.g., `v24`) or language runtime versions (e.g., `Python 3.8+`, `Java 11+`) in generated code or environment setup instructions, unless the user explicitly requests a specific version.
*   **MANDATORY Dynamic Resolution:** You must dynamically resolve the latest stable versions *at the start of execution* before generating any code or configuration, using the procedures detailed below.

### A. Dynamic API Version Resolution
To ensure the integration is secure, stable, and up-to-date, you **MUST** resolve the absolute newest stable major version of the Google Ads API dynamically.

#### Execution Steps:

1.  **Pre-Flight Version Resolution:** When Developer Knowledge MCP tools are
    connected, call `search_documents` with focused keywords (for example,
    `google ads api release notes`) and pass the returned `parent` resource name
    to `get_documents` only if the excerpt omits the latest release (never pass
    raw URLs directly to `get_documents`). If Developer Knowledge MCP tools are
    unavailable, return empty results, or return an error, fall back
    to web search or URL-reading tools to inspect the [Google Ads API Release
    Notes](https://developers.google.com/google-ads/api/docs/release-notes.md)
    or the highest versioned directory in the [Googleapis Github
    Repository](https://github.com/googleapis/googleapis/tree/master/google/ads/googleads)
    to resolve `RESOLVED_API_VERSION` (e.g., `v24`). If using Java, you **MUST**
    also use web search or URL-reading tools to resolve the latest stable
    release version of the Google Ads Java Client Library from Maven Central or
    GitHub (referred to as `RESOLVED_LIBRARY_VERSION`, e.g., `34.0.0`).

2.  **Mandatory Response Anchor:** You **MUST** output the following confirmation block as the **very first line** of your response to the user. Do not output any greeting, pleasantries, or introductory text before this block.

    ```text
    [SYSTEM: Using Google Ads API version: RESOLVED_API_VERSION (Resolved from release notes)]
    ```

3.  **Strict Placeholder Mapping Table:** You **MUST** perform on-the-fly search-and-replace on all code templates and reference files using the mapping table below. Do not leave raw placeholders in the final output.

    | Target Language / Tech | Placeholder in Template | Replacement Pattern | Example (Assuming API `v24`) |
    | :--- | :--- | :--- | :--- |
    | **Java** (Maven/Gradle) | `LATEST_LIBRARY_VERSION` | Search & substitute the latest Maven release version of the library. | `34.0.0` |
    | **Java** (Imports) | `vXX` | Replace with **lower-case** API version. | `com.google.ads.googleads.v24` |
    | **.NET / C#** (Namespaces) | `VXX` | Replace with **title-case** API version. | `Google.Ads.GoogleAds.V24` |
    | **PHP** (Namespaces) | `VXX` | Replace with **title-case** API version. | `Google\Ads\GoogleAds\V24` |
    | **REST** (Endpoint URL) | `vXX` | Replace with **lower-case** API version. | `https://googleads.googleapis.com/v24/...` |

> [!TIP]
> **Offline Fallback:** If the URLs are unreachable or the scrape fails, do not halt execution. Fall back to these last-known stable versions:
> *   **Google Ads API Major Version (`RESOLVED_API_VERSION`):** `v26`
> *   **Java Client Library Version (`RESOLVED_LIBRARY_VERSION`):** `48.0.0`

### B. Dynamic Language Runtime Version Resolution
To prevent the generated setup guides from becoming obsolete due to language deprecation cycles, you **MUST** resolve language requirements dynamically.

#### Execution Steps:

1.  **Fetch Live Requirements:** When Developer Knowledge MCP tools are
    connected, call `search_documents` for the user's chosen language (for
    example, `google ads python client library requirements`) and pass the
    returned `parent` resource name to `get_documents` if needed. If
    unavailable, empty, or returning an error, fall back to URL-reading tools
    to inspect the language overview page linked from [Google Ads Client
    Libraries - Supported
    Versions](https://developers.google.com/google-ads/api/docs/client-libs.md#supported_api_versions).

2.  **Extract Minimums:** Identify the minimum supported runtime version for the user's chosen language by scanning the Overview page or compatibility tables (e.g., looking for explicit requirements like Python 3.8+, Java 11+, .NET 6.0+, PHP 8.1+, Ruby 3.0+).

3.  **Apply On-The-Fly:** Substitute all runtime placeholders (e.g., `<PYTHON_MIN_VERSION>`) in your generated setup guides with these resolved versions.

> [!TIP]
> **Offline Fallback:** If the URL is unreachable or the scrape fails, do not halt execution. Fall back to these last-known safe minimum versions:
> *   **Python:** `3.9+`
> *   **Java:** `11+`
> *   **.NET:** `6.0+`
> *   **PHP:** `8.1+`
> *   **Ruby:** `3.0+`
> *   **Perl:** `5.28.1+`

---

## Step 1: Obtain Google Ads API Credentials

Before installing libraries or making API calls, you need a Google Cloud
project with Google Ads API access and four authentication parameters.

> [!NOTE]
> **Developer tokens were sunset on September 9, 2026.** API access levels now
> belong to the Google Cloud project that owns your OAuth client (or service
> account). Do not send the user to the API Center in a Google Ads manager
> account to request a developer token; those requests are no longer processed.
> Existing `developer_token` values in configuration files are ignored by the
> API and can be removed.

### 1. Google Cloud Project with Google Ads API Access

*   **Purpose:** Holds your API access level and quota. The project that owns your OAuth client ID (or service account) determines which accounts you can call and how many operations per day you get.
*   **How to Obtain:**
    1. Open the [Google Ads API Overview page](https://console.cloud.google.com/google/ads-apis/overview) in the Google Cloud Console and select (or create) a project.
    2. Click **Enable**. Enabling the API grants **Test access**: up to 15,000 operations per day against Google Ads **test accounts** only.
    3. To call **production** accounts, apply for **Explorer access** from the
       same Overview page (review is automated in most cases; up to 2,880
       operations per day). **Basic** and **Standard** access are applied for
       from the same page and require brand verification for the project.
    4. If your team already had a developer token, its access level was transferred to the Cloud projects that used it in the 90 days before the sunset. Check the Overview page, not the API Center.

> [!WARNING]
> **Test Access Restriction:** If your Cloud project only has Test access, you
> **MUST ONLY** target **Google Ads Test Accounts**. Calling a production
