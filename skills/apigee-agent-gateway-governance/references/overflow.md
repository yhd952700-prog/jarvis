
A gateway without `networkConfig` has no VPC route and cannot resolve the
callout host. **This skill builds it** (network attachment, egress attachment,
DNS peering): absence is a build step, not a blocker. It is silent, because
ordinary agent traffic goes to public Google endpoints and never enters the
VPC; only the Apigee callout fails.

```bash
gcloud network-services agent-gateways describe "$GATEWAY" \
  --location="$REGION" --project="$PROJECT" --format='value(networkConfig)'
gcloud network-security authz-policies list --location="$REGION" --project="$PROJECT"
```

A console-created gateway already carries an IAP `REQUEST_AUTHZ` CUSTOM
AuthzPolicy, which runs in a different phase, coexists cleanly, and is not
needed for the egress JWT ([Gotchas](references/gotchas.md), Agent Gateway).

**Attaching egress is one-way and affects live traffic:**
`egress.networkAttachment` is immutable once set and pins **all** gateway egress
into the VPC (the subnet must have Private Google Access or Cloud NAT, or agents
lose Google API access; the script refuses without one — see its egress checks
front, and offer to capture a known-good agent turn first on production
gateways.

-   `gateway.manageNetworkConfig: true` — run
    Always use the script: `agent-gateways import` is a whole-resource upsert
    that silently drops `registries`/`protocols` if hand-built.
-   `gateway.manageNetworkConfig: false` — print the invocation for the user; do
    not modify the gateway.

```bash
  --gateway "$GATEWAY" --project "$PROJECT" --region "$REGION" \
  --vpc "$VPC" --subnet "$SUBNET" --attachment "$ATTACHMENT" \
  --domain "$DNS_DOMAIN"            # add --yes only after approval
```

Either way, `networkConfig` must exist before the Apigee work starts: without
it every later step succeeds and governs nothing. The script also guards the
gateway import: the export's `etag` makes a concurrent edit fail the import
instead of being overwritten, and it injects `PROTOCOL_UNSPECIFIED` when the
export lacks `protocols`.

### 1. Apigee: enable a dedicated environment

Use a **dedicated environment** attached to **exactly one envgroup** (in two or
more, the gateway 404s every request with the extension never invoked; a
creates the env (omitting `type` on create, then PATCHing `BASE` to
`COMPREHENSIVE`), attaches it to the regional instance (~4 min, **locks the
environment** while running), and creates/attaches the envgroup (also completes
step 2):

```bash
  --org "$ORG" --env "$ENV" --region "$REGION" \
  --envgroup "$ENVGROUP" --hostname "$HOSTNAME"      # add --yes to apply
```

It creates **billable** resources and applies nothing without `--yes`; take
that agreement in the plan, not here. It is idempotent and resumable, and exits
2 when the environment is already in another envgroup or the envgroup exists
with a different hostname.

The env must carry `apigee-service-extension-enabled=true`. No `gcloud` flag
exists — PATCH the properties map over REST. **The PATCH replaces the entire
properties map:** GET it first and re-send every property to keep. Enabling this
does **not** disable Apigee Analytics (they coexist; Analytics is a separate
per-env add-on, [Gotchas](references/gotchas.md)).

```bash
# Read existing properties first, then PATCH the full merged map:
curl -s -H "Authorization: Bearer $TOKEN" \
  "https://apigee.googleapis.com/v1/organizations/$ORG/environments/$ENV"
curl -X PATCH -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  "https://apigee.googleapis.com/v1/organizations/$ORG/environments/$ENV?updateMask=properties" \
  -d '{"properties":{"property":[{"name":"apigee-service-extension-enabled","value":"true"}]}}'
```

### 2. Apigee: verify single envgroup on callout hostname

Already done if `ensure_apigee_environment.sh` ran. Otherwise confirm the
envgroup carries the exact callout hostname and the environment is in **exactly
one** envgroup (`GET .../envgroups/$ENVGROUP/attachments`). Both
`deploy_proxy.sh` and `assess_integration.sh` check this count and fail on >1
before changing anything; if it fires, use a dedicated environment.

### 3. Build the proxy from the template

```bash
gcloud apigee apis import organizations/$ORG/apis/$PROXY \
  --from-template=assets/apigee-proxy-template.yaml
```

-   **Relative paths:** `features:` entries resolve relative to the template's
    directory, not cwd. Moving an asset without updating `features:` fails the
    import with a bare `FileNotFoundError`.
-   **Context-aware access:** a `Permission denied` on an org you can access
    is the credential, not the access: with context-aware access on, the
    default gcloud credential is rejected. For any `gcloud` call, not only
    `import`, set `CLOUDSDK_AUTH_ACCESS_TOKEN` to the output of
    `gcloud auth application-default print-access-token`.
-   **Parameter overrides:** no `--parameters` flag exists. `gcloud` passes an
    empty caller-parameter map, so **edit `default` in every FEATURE file that
    declares the parameter**, not in the template (editing the template silently
    does nothing — e.g. `MA_CONTINUE_ON_ERROR` stays `ENFORCE`; `LLM_URI_MATCH`
    Vector Search IDs are the one exception: pass them as `deploy_proxy.sh`
    flags.
-   **Optional recipes:** add feature files to `features:`
    ([Recipes](references/recipes.md)).
-   **`tokenMetering.models` is NOT generative:** a bucket exists only as an
    `LLMTokenQuota` step in `assets/feature-token-metering.yaml` with a matching
    `*_TOKEN_LIMIT` parameter. Three exist: `gemini-pro`, `gemini-flash`, and
    `other`, the catch-all for any model whose name contains neither
    `pro`/`argon` nor `flash`/`hydrogen`. Omitting `other` silently unmeters
    every non-Gemini model; adding a bucket requires editing the feature file.

### 4. Deploy and confirm `EXTENSIBLE`

Deploy to the service-extension env and confirm
`GET .../environments/$ENV/deployments` reports
`proxyDeploymentType: EXTENSIBLE` (`STANDARD` will not govern agent egress). If
any policy calls a Google API (Model Armor, embeddings, Vector Search), deploy
with a service account or Apigee rejects it with `MISSING_SERVICE_ACCOUNT`:

```bash
curl -X POST -H "Authorization: Bearer $TOKEN" \
  ".../apis/$PROXY/revisions/$REV/deployments?override=true&serviceAccount=$DEPLOY_SA"
```

### 5. Networking (gateway → Apigee)

Create the PSC endpoint targeting the Apigee instance service attachment and the
private DNS A record ([Networking](references/networking-psc.md)). Confirm
`pscConnectionStatus=ACCEPTED` (requires your project on the instance
`consumerAcceptList`). The agent → gateway leg is the prerequisite above.

### 6. Bind the gateway

Create AuthzExtension, then AuthzPolicy — only after DNS resolves and the proxy
is deployed (the extension is inert until then). **Copy and substitute the
shipped assets; do not invent the YAML** — `assets/authz-extension.example.yaml`
(carries `wireFormat: EXT_PROC_GRPC`, `failOpen`, `authority`/`service`, and
`metadata` body flags `apigee-request-body`/`apigee-response-body: "true"` —
omitting those silently leaves bodies empty) and
`assets/authz-policy.example.yaml` (`customProvider`/`httpRules`).

```bash
gcloud service-extensions authz-extensions import "$AUTHZ_EXT" \
  --source=authz-extension.yaml --location="$REGION" --project="$PROJECT"
gcloud beta network-security authz-policies import "$AUTHZ_POLICY" \
  --source=authz-policy.yaml --location="$REGION" --project="$PROJECT"
```

**AuthzPolicy resource paths require the project NUMBER, not the ID** (both
`target.resources` and `customProvider.authzExtension.resources`). Resolve it
yourself, and **never copy the number from `serviceExtensionsServiceAccount`**
(that is the Google-managed tenant project). A wrong number imports cleanly and
targets nothing.

### 7. Verify

**Cannot test with `curl`** — the host is internal and expects the gateway's
and read back with `--session`. Expect **one** transaction per turn per governed
shape under a suffix list this narrow; empty `[]` alone does not prove the
callout is dead (run the refusal probe in [Verify](references/verify.md)).

## Hard rules

-   **Gate every step:** an ungated `continueOnError="false"` policy faults on
    promptless calls and breaks the agent turn. Widening the AuthzPolicy sends
    all agent egress (session create/read, `appendEvent`, OpenTelemetry exports
    — measured at 12 calls for one single-question turn, of which one was the
    model call) through ext-proc. Gate every step (e.g.
    `(request.uri Like "*generateContent*")`) so policies stay safe to widen.
-   **Normalize request bodies once at priority 15
    (`assets/feature-normalize.yaml`):** `LLM_URI_MATCH` is shared, so widening
    it arms every feature gated on it at once, including fail-closed Model Armor
    (priority 20). Model Armor (20) and semantic cache (30) both read
    `agw.user_prompt` set at priority 15; quotas read `agw.total_tokens` set on
    the response path by metering JS, which normalizes the count across both
    wire shapes.
-   **Never fail-close on metering:** keep `continueOnError="true"` on metering
    JS and quota policies so a metering bug cannot break LLM traffic.
-   **Token enforcement (`assets/feature-token-enforce.yaml`) is opt-in:** add
    it only when the user asks for a hard cap, because it refuses traffic.
    Request-flow `EnforceOnly` policies share each `SharedName` with
    response-flow `CountOnly` policies (returns **429**, model never called).
    Never offer response-flow `CountOnly=false` (cannot gate an in-flight answer
    and freezes the counter). Always disclose two caveats: enforcement is **one
    request late** (the turn that crosses the limit completes, and the caller's
    next request gets the 429; token cost is unknown until the model answers)
    and buckets on the **requested** model, which under an OpenAI alias can
    differ from the resolved model the counting side bills. Both traps present
    as "it never refuses" ([Gotchas](references/gotchas.md)).
-   **Normalize model names and use scalar JSONPath:** OpenAI-compatible
    endpoints send an alias in the request and a resolved name in the response
    (`google/gemini-4-argon`); bucket in JS rather than exact-matching raw
    names. Pass `true` as the third argument to `jsonPath` whenever extracting a
    scalar.

## References

-   [Modes and defaults](references/modes.md) — **read first.** Capability
    overview, dev vs prod, defaults, durations, cost disclosure, interlocks,
    assess interpretation
-   [Networking](references/networking-psc.md) — both network legs, PSC, DNS,
    acceptance
-   [Recipes](references/recipes.md) — Model Armor and semantic cache. Model
    Armor `ENFORCE` (default) or `DRY_RUN` is `modelArmor.mode`, which sets
    `MA_CONTINUE_ON_ERROR` ([Modes](references/modes.md))
-   [Verify](references/verify.md) — debug sessions, refusal probe, checklist
-   [Setup](references/setup.md) — SDK, project, billing, APIs, region, auth,
    IAM
-   [Gotchas](references/gotchas.md) — 63 failure modes indexed by symptom
-   [Usage Attribution](references/attribution.md) — required request tagging
-   `assets/apigee-agent-gateway-governance.example.yaml` — input contract
    schema
-   `assets/apigee-proxy-template.yaml` — AFT template; features merge by
    `priority` beside it: `assets/feature-identity.yaml` (10),
    `assets/feature-token-enforce.yaml` (12), `assets/feature-normalize.yaml`
    (15), `assets/feature-model-armor.yaml` (20),
    `assets/feature-semantic-cache.yaml` (30),
    `assets/feature-token-metering.yaml` (50); only identity, normalize and
    token-metering are in the default `features:` list
-   `assets/authz-extension.example.yaml`, `assets/authz-policy.example.yaml` —
    step-6 resource templates
    prod); prints Setup Status Summary then per-check table (`--json` carries
    both). Lead with the summary and read out the **Enforcement** row. Run
    before planning; its output decides CREATE vs REUSE (`TODO` = build step;
    only `FAIL` exits non-zero)
    instance, create/attach single envgroup (`--yes` gated)
    peering via read-modify-write (`--yes` gated)
    Vector Search index & endpoint, read back domain (`--yes` gated, ~34 min,
    bills continuously per node-hour)
    billing (editing the YAML does not); refuses until deployed proxy drops
    `SCL-lookup` (`--yes` gated)
    (`--dry-run` default, `--yes` to apply)
    the server returned, flagged "CLAMPED from ..." when shorter than asked) and
    print the `verify.md` checklist
