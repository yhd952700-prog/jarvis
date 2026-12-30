1.  **Product and location.** Keep incidents matching the observed product and
    location (or all active incidents on a general project check). Regions,
    zones, multi-regions (such as `us`, `europe`, `asia`), and `global` are
    distinct PSH locations, and any hierarchy between them is product-specific:
    *   Exact location named (e.g., `europe-west1` or `us-west1-a`): stay within
        that exact location for the impact verdict. If no incident matches that
        exact location, still mention active or recently closed incidents in
        proximate locations (e.g., other zones in `us-west1`, its containing
        region, or a `europe` multi-region incident) as helpful context without
        marking the project `IMPACTED`.
    *   Vague location named (e.g., "Europe" or "US"): match broadly across
        every location that fits the description.

    If an `eventImpacts` entry omits `location` (e.g., emerging or informational
    events), check `title` and `description` before ruling out a location match.
2.  **Event state.** Before checking the timeline:
    *   `detailedState` `MERGED`: consolidated into `parentEvent`, not resolved.
        Because closed (`MERGED`) events receive no further updates, follow
        `parentEvent` via `get_project_event` until reaching a root event that
        is not `MERGED`, and replace the merged events with it. Treat the root
        event as the **single source of truth** for active/closed state,
        `relevance`, impact verdict, linked `impacts`, and published
        symptoms/workarounds (never carry forward superseded child symptoms, and
        assess the root event even when its `eventImpacts` names an underlying
        service).
    *   `detailedState` `EMERGING` (Google is still investigating): an active
        incident, reported with the emerging-incident wording in Step 5.
    *   `detailedState` `FALSE_POSITIVE` or `AUTO_CLOSED`: does **not** match.
3.  **Timeline.** Pick the window, then compare the reference time with it.
    *   *Window:* when a location was named, use the `eventImpacts` entries
        matching the observed product and location. The window opens at their
        earliest `startTime`, stays open while any of them is `AFFECTED`, and
        closes at their latest `endTime` once all are `RESOLVED`, even if the
        event stays `ACTIVE` elsewhere. Otherwise, or when the matching entries
        carry no granular status, use the event's `startTime` to `endTime` (open
        while the event is `ACTIVE`).
    *   *Comparison* (`startTime` often lags symptom onset):
        *   Reference time inside the window: **matches**.
        *   Up to **4 hours before** the window opens: **matches** (note that
            symptoms preceded `startTime`).
        *   More than 4 hours before the window opens: does **not** match
            (mention only as a possible aggravating factor since `startTime`).
        *   Window closed within **1 hour before** the reference time: **recent
            close** (`INCONCLUSIVE`); state how long before the reference time
            it closed.
        *   Window closed more than 1 hour before the reference time: does
            **not** match.
4.  **Event details.** Call `get_project_event` for surviving matches and read
    the latest update's symptom and workaround (unless full history was
    requested).
5.  **Resource-level impacts (informational only).** Query
    `list_project_impacts` (or its REST/`gcloud beta` equivalent) with
    `filter` `events:"{event.name}"` for every
    surviving incident (the root event, never a `MERGED` one) and report what
    it returns, but never derive the verdict from it. Even for products with
    resource-level impact coverage, product teams can detect resource-level
    impact only for some incidents and PSH does not say which, so an empty list
    never means "not impacted".
    *   `asset.assetName` uses numeric `{project_number}`, not `{project_id}`—
        match customer-named resources by `assetType`, location, and resource
        name. If a named resource is absent while other project resources
        appear, report both facts.
6.  **Fresh state.** Re-fetch incident data from earlier turns or alert payloads
    before issuing a verdict.

### Step 4: Issue the verdict

PSH `Event.relevance` and the skill verdict are distinct, and the verdict comes
from events only: resource-level impact results (listed impacts, an empty list,
or a failed call) never change it.

1.  **`IMPACTED`** if any matching incident's `Event.relevance` is `IMPACTED`
    or `RELATED`. The verdict makes no distinction between the two; Step 5
    reports each event's `relevance`. **Never treat `RELATED` as "not impacted"
    or skip it when asked for "only impacting" incidents**: it is PSH's
    strongest signal for products without project-level or resource-level
    impact support.
2.  **`INCONCLUSIVE`** if the `events` call failed, the observed product is not
    onboarded to PSH, the project ID is missing in a headless flow, or a
    matching incident's window (Step 3) closed within 1 hour before the
    reference time. State why. A failed `impacts` call alone never makes the
    verdict `INCONCLUSIVE`.
3.  **`NO_IMPACT_IDENTIFIED`** when `events` succeeded for a PSH-covered product
    and:
    *   No incident matches, **or**
    *   Every match has a `relevance` other than `IMPACTED` or `RELATED`
        (`NOT_IMPACTED`, `PARTIALLY_RELATED`, or `UNKNOWN`).

    **Never present this as an all-clear**: incident declaration can lag
    symptoms. State this caveat and suggest checking the workload or re-checking
    PSH if symptoms persist.

### Step 5: Report

Report in concise prose for interactive and headless callers alike, with the
granular status table below (see
[Report examples](references/report-examples.md)). For multi-project checks,
give each project its own verdict and describe shared incidents once. Include in
order:

1.  **Impact verdict** (one per project; use these exact tokens, the second
    `IMPACTED` form for `EMERGING` incidents, and list every matching event ID):
    *   `Status: IMPACTED -- Project {project_id} is affected by incident {event_id} (PSH relevance {relevance}).`
    *   `Status: IMPACTED -- Project {project_id} matches emerging incident {event_id}, which Google is still investigating (PSH relevance {relevance}).`
    *   `Status: NO_IMPACT_IDENTIFIED -- No PSH incident impacting project {project_id} was identified at this time.`
    *   `Status: INCONCLUSIVE -- Impact on project {project_id} could not be determined: {reason}.`
2.  **Project ID source** (prompt, alert payload, resource name, request
    context).
3.  **Event summary** (one per matching event; every active event on a general
    project check): title, event ID, `relevance`, state, window, and how it
    correlates with observed symptoms. List incidents in proximate locations
    separately as context.
4.  **Granular status** (per event, right after its summary): a table with one
    row per `eventImpacts` entry, so the status of each product and location
    stands out (omit it when no entry carries granular status):

    | Product | Location | Status | Start | End |
    | :--- | :--- | :--- | :--- | :--- |
    | {productName} | {locationName} | {AFFECTED or RESOLVED} | {startTime} | {endTime, or "ongoing"} |
5.  **Resource-level impacts** (per event): each returned impact's
    `assetName`, `assetType`, and `description`/timestamps, or when none were
    returned:
    *   Empty `impacts` on a product with resource-level impact coverage: `"PSH
        has not listed any resource-level impacts for this incident.
        Resource-level impacts are not available for every {product} incident
        yet, so this project can still be impacted."`
    *   Empty `impacts` on a product/resource type without coverage:
        `"Resource-level impacts are not supported for
        {product_or_resource_type} yet."`
    *   Failed `impacts` call: `"Resource-level impacts could not be retrieved:
        {reason}"`, with the same failure detail as for a failed `events` call
        (never claim none were listed, and never invent resource names)
6.  **Symptoms and workarounds** (per event): quote the latest update ("No
    workaround published" if empty).
7.  **PSH links**: per event,
    `https://console.cloud.google.com/servicehealth/incidentDetails/{event_name}?project={project_id}`
    (`/` in `event.name` encoded as `%2F`); and in every report whose project ID
    is known, whatever the verdict, the events dashboard
    `https://console.cloud.google.com/servicehealth/incidents?project={project_id}`.

## References

Read each reference only when its condition applies, to keep context small:

*   [Usage Attribution](references/attribution.md): before the first command.
*   [PSH coverage: supported products and resource-level impacts](references/coverage.md):
    only when the live Supported products and locations page cannot be fetched.
*   [Errors and resolutions](references/errors.md): only after a call fails.
*   [REST API and gcloud fallback](references/rest-fallback.md): only when MCP
    is unavailable.
*   [Report examples](references/report-examples.md): when writing the report.
*   [PSH concepts](https://docs.cloud.google.com/service-health/docs/concepts.md)
    and [PSH MCP reference](https://docs.cloud.google.com/service-health/docs/reference/mcp.md)
