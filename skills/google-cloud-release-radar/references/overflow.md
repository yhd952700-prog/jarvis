        release-notes page from `docs.cloud.google.com` via `web_fetch` or
        `curl` (excluding `.xml` RSS/Atom feed endpoints), **always append
        `.md` to the URL** to retrieve clean, token-efficient Markdown
        instead of HTML:
        -   `https://docs.cloud.google.com/release-notes.md`
        -   `https://docs.cloud.google.com/bigquery/docs/release-notes.md`
        -   `https://docs.cloud.google.com/spanner/docs/release-notes.md`

2.  **Optional Historical SQL Query via BigQuery**: Always estimate bytes
    scanned with `--dry_run` before executing:

    ```bash
    export CLOUDSDK_METRICS_REQUEST_ATTRIBUTION="agent-skills/1.0 (skill:google-cloud-release-radar)"
    bq query --use_legacy_sql=false --dry_run \
      'SELECT product_name, release_note_type, published_at, description
       FROM `bigquery-public-data.google_cloud_release_notes.release_notes`
       WHERE published_at >= DATE_SUB(CURRENT_DATE(), INTERVAL 14 DAY)
       ORDER BY published_at DESC
       LIMIT 50'
    ```

---

### Workflow 5: Presenting the Digest, Webhook Delivery, & Cleanup

1.  **Synthesize Executive Highlights**:
    -   Lead with a concise **Executive Summary** highlighting breaking changes,
        deprecations, security bulletins, and major GA launches relevant to the
        user's workload.
    -   Group items by product under **Product Release Notes** with publication
        dates, type badges (`FEATURE`, `DEPRECATION`, `FIX`, `SECURITY`), and
        direct documentation links.

2.  **Optional Google Chat Webhook Delivery**: If the user provides an incoming
    Google Chat webhook URL and explicitly confirms sending a notification:

    ```bash
    python3 scripts/release_radar.py --check --days 7 --notify-webhook "https://chat.googleapis.com/v1/spaces/{space_id}/messages?key={key}&token={token}"
    ```

3.  **Cleanup / Teardown**: If the user wants to reset or remove local watchlist
    state and cached hashes:

    ```bash
    rm -rf ~/.config/google-cloud-release-radar
    ```

---

## Bundled Resources

-   [Usage Attribution](references/attribution.md): Required
    `CLOUDSDK_METRICS_REQUEST_ATTRIBUTION` and `User-Agent` telemetry
    conventions.
-   [Feed Catalog](references/catalog.json): Machine-readable index of 368
    Google Cloud product release note feeds and 4 curated product bundles.
-   [Release Radar CLI](scripts/release_radar.py): Dependency-free Python 3 CLI
    for managing watchlists and concurrently fetching and enriching Google Cloud
    release note feeds.
