
| 🔴 **High Risk** | **Breaking Change** | Immediate risk of blocking legitimate production traffic upon cutover. Example: `methodenforcement-v422-stable` only permits `GET`, `HEAD`, `POST`, `OPTIONS`, and **blocks `PUT`, `PATCH`, `DELETE`** requests. Requires customer confirmation and API path/signature exemptions. |
| 🟡 **Medium Risk** | **Attention Required** | Behavioral shifts that should be validated in Preview Mode before enforcement:<br>• **Coverage Expansion**: Sensitivity level 4 activates significantly more signatures (for example, RCE expands from 11/15 to 44 signatures; SQLi expands to 60 signatures).<br>• **Deprecated Exemption Lost**: Legacy rule opted out of any of the 15 retired CRS 3.0/3.3 IDs (`981172`, `981173`, `980130`, `949110`; SQLi: `942110`; RCE: `932100`, `932105`, `932106`, `932110`, `932115`, `932150`; Scanner Detection: `913101`, `913102`, `913110`, `913120`), which are omitted in 4.22.<br>• **Custom Filter Continuity**: Preserved custom header/cookie/query/IP conditions combined with WAF calls. |
| 🟢 **Low Risk** | **Clean Upgrade** | Direct 1:1 ruleset translation with preserved active opt-outs and no expected behavioral divergence (for example, standard SQLi or XSS rules). |
| ⚪ **No Action** | **Pass-Through** | Non-OWASP rules (pure IP allowlist/denylist, rate limiting, default rule). Carried over unchanged. |

<!-- mdformat on -->

### Step 3: Upgrade Mode Selection and User Alignment

Engage the customer with findings before applying changes:

1.  **Report Findings**: State how many WAF rules will be upgraded, signature
    coverage expansions, and any deprecated signatures being retired.
2.  **Method Enforcement Warning**: If `methodenforcement` is present, warn: >
    *"Notice: Method Enforcement in CRS 4.22 permits only GET, HEAD, POST, and
    OPTIONS. If your application handles REST API updates (PUT, PATCH, DELETE),
    these methods will be blocked with HTTP 403. Would you like to add an
    exemption for API paths or opt out of rule id911100?"*
3.  **Explain Differences Between Modes**:
    -   **Preview Mode (Recommended)**: Keeps existing legacy rules actively
        enforcing while deploying corresponding upgraded CRS 4.22 preview rules
        with `preview = true` at a lower numeric priority number (higher
        evaluation priority, for example, `PRIORITY - 5`). Traffic is evaluated
        first by preview rules and logged to Cloud Logging without blocking,
        ensuring zero risk of downtime or false positives prior to cutover.
        Requires sufficient quota under the 200-rule limit.
    -   **In-Place Upgrade**: Directly modifies the CEL expressions and
        `preconfiguredWafConfig` on existing rule priority numbers in-situ.
        Immediate enforcement with zero additional rule overhead, but carries
        cutover risk if new signatures or method enforcement block valid
        traffic.
4.  **Quota Guardrail (200 Rules)**:
    -   Calculate projected rule count: `current_total_rules +
        in_scope_waf_rules`.
    -   If projected count > 200, alert the customer: > *"Cloud Armor enforces a
        maximum limit of 200 rules per security policy. Deploying in Preview
        Mode would require PROJECTED_COUNT rules. The upgrade cannot proceed
        in Preview Mode. We must either perform an In-Place Upgrade or
        consolidate rules."*
5.  **Priority Spacing Guardrail (Preview Mode)**:
    -   If an in-scope WAF rule at `PRIORITY` immediately follows another rule
        at `PREV_PRIORITY` with no free integer priority slot between them
        (for example, `999` and `1000`, or a WAF rule at priority `0`), alert
        the customer: > *"Rule PRIORITY cannot be deployed in Preview Mode
        because the preceding rule at priority PREV_PRIORITY leaves no open
        priority number between PREV_PRIORITY and PRIORITY (and placing the
        preview rule above PREV_PRIORITY would change evaluation order). To use
        Preview Mode, please readjust your rule priorities to leave at least one
        open priority slot before PRIORITY, or choose an In-Place Upgrade."*
    -   **Do NOT automatically re-number existing customer rules**: Because rule
        priorities act as primary identifiers in Cloud Armor and are often tied
        to Terraform/IaC resources and SIEM alerting filters, never silently
        shift existing customer rule priorities to make room. If the customer
        explicitly asks you to readjust their rule priorities for them, first
        warn them about potential Terraform/IaC state drift and confirm the
        exact new priority numbers before executing any priority changes.

### Step 4: Rule Transformation Logic

#### A. Ruleset Name Translation

Translate legacy ruleset names according to the mapping table in
[ruleset_mappings.md](references/ruleset_mappings.md):

-   Stable: `sqli-stable` to `sqli-v422-stable`, `rce-stable` to
    `rce-v422-stable`
-   Canary: `sqli-canary` to `sqli-v422-canary`
-   3.3 Stable: `sqli-v33-stable` to `sqli-v422-stable`, `nodejs-v33-stable`
    to `generic-v422-stable`

#### B. CEL Opt-Out and Opt-In Translation

-   Legacy `evaluatePreconfiguredExpr(ruleset, ['id1', 'id2'])` is strictly an
    **opt-out (disabled)** list.
-   Convert to native 4.22 syntax:

    ```cel
    evaluatePreconfiguredWaf('sqli-v422-stable', {'opt_out_rule_ids': ['owasp-crs-v042200-id942120-sqli']})
    ```
-   Remap signature IDs: `owasp-crs-v030001-idSIGNATURE_ID-GROUP` to
    `owasp-crs-v042200-idSIGNATURE_ID-GROUP`. *(Exception: Standalone CVE
    signatures such as `cve-canary` signatures `owasp-crs-v030001-id*-cve` and
    `google-mrs-*` retain their original IDs and must not be remapped to
    `v042200` or dropped).*
-   Drop all 15 deprecated CRS 3.0/3.3 signature numbers (`981172`, `981173`,
    `980130`, `949110`; SQLi: `942110`; RCE: `932100`, `932105`, `932106`,
    `932110`, `932115`, `932150`; Scanner Detection: `913101`, `913102`,
    `913110`, `913120`).

#### C. Fine-Tuning (`preconfiguredWafConfig`)

For rules with structured `preconfiguredWafConfig.exclusions[]`:

-   Update `targetRuleSet` to the CRS 4.22 equivalent.
-   Remap `targetRuleIds` to `v042200` and drop deprecated IDs. **Warning**: If
    an exclusion's `targetRuleIds` list becomes empty (`[]`) after dropping
    retired IDs, remove the entire exclusion entry rather than leaving
    `targetRuleIds: []` (otherwise an empty `targetRuleIds` list exempts the
    entire ruleset).
-   Carry over all field exclusions (`requestHeadersToExclude`,
    `requestCookiesToExclude`, `requestQueryParamsToExclude`,
    `requestUrisToExclude`, `requestBodiesToExclude`) and match operators
    without modification.
-   Details in [fine_tuning_and_cel.md](references/fine_tuning_and_cel.md).

### Step 5: Execution Delivery and Verification

(or transformed policy JSON via `--format=json` for `security-policies import`)
rather than hand-typing nested CEL quotes or hand-editing policy JSON. The
script deterministically handles open preview priorities, shell quote escaping,
retired signature removal, `preconfiguredWafConfig` ruleset alignment, and Cloud
Armor's 256-character rule description limit.

#### Delivering In-Place Upgrade

Execute `gcloud compute security-policies rules update`:

```bash
gcloud compute security-policies rules update PRIORITY \
  --security-policy="POLICY_NAME" \
  --project=PROJECT_ID \
  --expression="UPGRADED_EXPRESSION"
```

#### Delivering Preview Mode Upgrade

Deploy preview rules at a numeric priority strictly between the immediately
preceding rule and `ENFORCED_PRIORITY` (`PREV_PRIORITY < PREVIEW_PRIORITY <
ENFORCED_PRIORITY`) using `rules create`:

```bash
gcloud compute security-policies rules create PREVIEW_PRIORITY \
  --security-policy="POLICY_NAME" \
  --project=PROJECT_ID \
  --expression="UPGRADED_EXPRESSION" \
  --action="ACTION" \
  --preview \
  --description="PREVIEW: Upgraded CRS 4.22 Rule for Priority ENFORCED_PRIORITY"
```

#### Telemetry Verification in Cloud Logging

Instruct the customer to inspect preview logs before cutover:

```bash
gcloud logging read '
  resource.type="http_load_balancer" AND
  jsonPayload.enforcedSecurityPolicy.name="POLICY_NAME" AND
  jsonPayload.previewSecurityPolicy.priority:*
' --project=PROJECT_ID --limit=20
```

--------------------------------------------------------------------------------

## Critical Gotchas and Domain Rules

1.  **`evaluatePreconfiguredExpr` is NEVER Opt-In**: The array in legacy
    `evaluatePreconfiguredExpr` was strictly an exclusion (opt-out) list.
    Treating it as opt-in would inadvertently disable all other signatures in
    that ruleset!
2.  **Never Re-introduce Deprecated Signatures**: All 15 retired CRS 3.0/3.3
    signature numbers (`981172`, `981173`, `980130`, `949110`; SQLi: `942110`;
    RCE: `932100`, `932105`, `932106`, `932110`, `932115`, `932150`; Scanner
    Detection: `913101`, `913102`, `913110`, `913120`) were removed in CRS 4.22.
    Keeping them in `opt_out_rule_ids` or `targetRuleIds` causes Cloud Armor API
    schema rejections.
3.  **Method Enforcement Defaults**: CRS 4.22 Method Enforcement blocks `PUT`,
    `PATCH`, and `DELETE`. Never perform a silent in-place upgrade of method
    enforcement without user confirmation.
4.  **Preview Rule Priorities and Cutover Safety**: Cloud Armor evaluates rules
    in ascending priority order (`0` to `2147483647`). A preview rule must
    evaluate *before* the enforcing rule it previews, but *after* any preceding
    rule (`PREV_PRIORITY < PREVIEW_PRIORITY < ENFORCED_PRIORITY`) so it never
    crosses intervening `allow` or custom rules. During cutover to full
    enforcement, update the original `ENFORCED_PRIORITY` rule in-place to CRS
    4.22 and delete `PREVIEW_PRIORITY` rather than promoting `PREVIEW_PRIORITY`
    in place.
5.  **Atomic Import for Structured Exclusions (Avoiding HTTP 400)**: When a
    policy contains complex `preconfiguredWafConfig` blocks, export the policy
    hand-editing JSON), and apply it via `gcloud compute security-policies
    import` to ensure atomic updates. Before importing, ensure every
    `preconfiguredWafConfig.exclusions[].targetRuleSet` matches the upgraded
    `v422` ruleset name in the rule expression, no retired signature IDs remain,
    and all rule descriptions are `<= 256` characters (`upgrade_policy.py`
    enforces all three automatically).
6.  **Preserve Standalone CVE Signatures (`cve-canary`)**: `cve-canary` is an
    out-of-band rule for specific vulnerabilities (for example, Log4j
    CVE-2021-44228 / CVE-2021-45046, React RCE CVE-2025-55182). Its signature
    IDs (`owasp-crs-v030001-id044228-cve`, `id144228-cve`, `id244228-cve`,
    `id344228-cve`) are valid and retain the `v030001` prefix. Only upgrade the
    syntax to `evaluatePreconfiguredWaf('cve-canary', ...)`; never rewrite them
    to `v042200` or drop them as deprecated.

--------------------------------------------------------------------------------

## References and Resources

-   [ruleset_mappings.md](references/ruleset_mappings.md): Full CRS 3.0 / 3.3 to
    4.22 ruleset mapping, sensitivity levels, and signature counts.
-   [fine_tuning_and_cel.md](references/fine_tuning_and_cel.md): CEL syntax
    options, structured `preconfiguredWafConfig` exclusions, and method
    enforcement mitigations.
-   [gcloud_recipes.md](references/gcloud_recipes.md): Copy-pasteable `gcloud`
    recipes for audit, preview mode, and Cloud Logging queries.
    script.
-   [contributing.md](references/contributing.md): Domain and code invariants
    for maintaining this skill.
