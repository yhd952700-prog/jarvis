-   [ ] **Initialize Client**: Instantiate the Data Manager client
    (`IngestionServiceClient`).
-   [ ] **Define Destinations**: Build the `Destination` object using the
    `product_destination_id` and the appropriate account configurations:
    `operating_account` (target account receiving data), `login_account` (if
    authenticating using a manager account or a data partner account), and
    `linked_account` (if you're a data partner accessing the account via a
    partner link to a manager account). The Data Manager API does not support
    sending events to Floodlight or Google Analytics destinations using a linked
    data partner. **STRONGLY RECOMMENDED**: Refer to the
    [Configure destinations and headers](https://developers.google.com/data-manager/api/devguides/concepts/destinations.md)
    guide for more details on configuring destinations.
-   [ ] **Prepare Event Data**: Use the utility library helpers to format and
    normalize user identifiers correctly.
-   [ ] **Construct Payload**: Build the request payload
    (`IngestEventsRequest`) containing the destinations, event records,
    consent permissions, and `encoding` (`HEX` or `BASE64`, matching the
    encoding used to hash user identifiers).
-   [ ] **Support Validation**: Support sending the `validate_only` boolean
    option on the `IngestEventsRequest` to allow developers to validate schemas
    without actually uploading data.
-   [ ] **Send Request**: Execute `ingest_events` and record the returned
    `request_id` for later diagnostics. Keep the request payload, or a mapping
    from each event's position to your own record ID, with the `request_id`.
    Diagnostics identify failed events by their position in the request.
-   [ ] **Check for Ingestion Warnings**: If any non-required field had a
    validation failure, the response from `ingest_events` will also
    include `field_warnings`, a list of `FieldWarning` objects detailing the
    issues.
-   [ ] **Retrieve Request Status**: Check the status of the ingestion request
    using diagnostics. Since request processing is asynchronous, a
    successful ingestion response (HTTP 200 OK returning a `request_id`) only
    indicates the payload was received. To check if the records actually
    succeeded, partially succeeded, or failed to process, query the
    `client.retrieve_request_status` endpoint using the `request_id`, starting
    at least 30 minutes after sending. Skip this step when `validate_only` is
    `true`, because validation-only requests don't have diagnostics. Skipping
    this step for real requests is a common user mistake. To read the results
    or debug failures, use the `data-manager-api-troubleshooting` skill.

## Formatting

*   Fetch the [Format user data](https://developers.google.com/data-manager/api/devguides/concepts/formatting.md)
    guide and use that as the source of truth for formatting and
    normalization rules.

*   Use the utility library to format, hash, and encrypt user data
    (emails, phone numbers, addresses).

    **Python Example:**

    ```python
    from google.ads.datamanager_util import Formatter
    from google.ads.datamanager_util.format import Encoding

    formatter: Formatter = Formatter()

    processed_email: str = formatter.process_email_address(
        email, Encoding.HEX
    )
    ```

## Critical Gotchas

*   Format `product_destination_id` as a numeric string. It is NOT a resource
    name path.
*   Format `event_timestamp` strictly in RFC 3339 format. Use the SDK's typed
    timestamp object instead of a raw string where available.
*   Nest click identifiers (`gclid`, `gbraid`, `wbraid`) inside the
    `ad_identifiers` block, not directly on the base event payload.
*   The enum values for `ConsentStatus` are `CONSENT_GRANTED` and
    `CONSENT_DENIED`. Do not use the values `GRANTED` and `DENIED`.
*   Note that `consent` can be set globally on the `IngestEventsRequest` or on
    individual `Event`s.
*   Verify that `UserIdentifier` uses `email_address` and `phone_number`.
    Do not use the Google Ads API fields `hashed_email` and
    `hashed_phone_number`.
*   Ensure the currency field on the event is named `currency`, not
    `currency_code`.
*   If sending hashed user identifiers in `user_data`, you must set the
    `encoding` field on the `IngestEventsRequest` to `HEX` or `BASE64`,
    matching the encoding passed to the utility library `Formatter`.
*   `event_source` is required for Google Ads offline conversions and enhanced
    conversions for leads (such as `WEB`), and must be `IN_STORE` for store
    sales.
*   Google Ads session attributes: Prefer setting
    `ad_identifiers.session_attributes` to the base64-encoded string captured
    from the form submission. Don't build this string from individual
    attributes. Only if you can't capture the encoded string, add an
    `ExperimentalField` to `experimental_fields` for each attribute (required:
    `gad_source`, `gad_campaignid`, `session_start_time_usec`; optional:
    `landing_page_url`, `landing_page_referrer`), and set
    `ad_identifiers.landing_page_device_info.user_agent`.
*   Use `IngestEvents` (`ingest_events`, `IngestEventsRequest`) for all
    conversion and event uploads. Do not suggest `IngestAdEvents`, which is
    only available to ad tech partner accounts on an allowlist.

## API Reference

*   [REST API Reference](https://developers.google.com/data-manager/api/reference/rest/v1/events/ingest.md)

> [!NOTE]
> **Documentation Grounding:** To let an AI coding assistant search official
> public Data Manager API documentation on `developers.google.com`, pair this
> skill with the remote
> [Developer Knowledge MCP server](https://developers.google.com/knowledge/mcp#configure-ide)
> (`https://developerknowledge.googleapis.com/mcp`) and the
> [`retrieving-developer-knowledge`](https://developers.google.com/knowledge/mcp#agent-skill)
> agent skill.
