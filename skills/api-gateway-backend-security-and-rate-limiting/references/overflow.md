
   - If the specification enables MCP (`x-google-api-management.mcp`), configure exactly one JWT or API key scheme on `tools-list` (also list a JWT scheme in the root `security` list), and review operation opt-outs using [MCP Traffic Security](references/mcp-traffic-security.md). To set up or name MCP tools, use the `api-gateway-mcp-server` skill. If it is not installed, see [Configure Model Context Protocol](https://docs.cloud.google.com/api-gateway/docs/mcp-configure.md).
3. **Run the quota metric validation loop BEFORE running `api-configs create`:**
   - If neither the active specs nor `{candidate_openapi_spec}` define quota metrics (`x-google-management.metrics` or `x-google-api-management.metrics`), skip this step.
   - Request human approval before creating an API config that defines or modifies quotas, because `api-configs create` immediately replaces quota definitions across all gateways of the API.
     ```bash
       --spec={candidate_openapi_spec} \
       --project={project_id} \
       --api={api_id}
     ```
   - Escape hatch for offline environments without `gcloud` access (pass `--baseline-spec` for every config currently served by a gateway of the API):
     ```bash
       --spec={candidate_openapi_spec} \
       --baseline-spec={previous_openapi_spec} \
       --dry-run
     ```
4. **Create the API config, update the gateway, enable the managed service, and lock down the backend:**
   - Follow Steps 4–5 of [Backend Security](references/backend-security.md) to run `gcloud api-gateway api-configs create` and `gcloud api-gateway gateways update` (request human approval before updating a production gateway), enable the API's `managedService` in consumer projects ([Client Authentication](references/client-authentication.md)), and then lock down `{backend_service}` (remove public invoker bindings and turn on the invoker IAM check).
   - If `api-configs create` fails with an OpenAPI error, use the `api-gateway-openapi-spec-authoring` skill. If it fails with another error, such as an IAM or service account error, use the `api-gateway-troubleshooting` skill. If the skill is not installed, read the error text, and compare the spec with the templates in the references or the IAM roles in Prerequisites.
   - Verify that direct calls to the backend URL (`*.run.app`, or `*.cloudfunctions.net` for a 1st gen function) return `403`, unauthenticated calls to the gateway `defaultHostname` return `401`, and authenticated calls return `200`.
   - If you get another result, use the `api-gateway-troubleshooting` skill. If it is not installed, check which API config each gateway serves, and check the `roles/run.invoker` (or `roles/cloudfunctions.invoker`) binding of `{gateway_sa_name}` on `{backend_service}`.

## Pre-Deployment Checklist

- [ ] Dedicated `{gateway_sa_name}` is granted `roles/run.invoker` (or `roles/cloudfunctions.invoker`). Only after every gateway of the API serves a config with `--backend-auth-service-account`, public invoker bindings (`allUsers`, `allAuthenticatedUsers`) are removed and the invoker IAM check is on.
- [ ] If operations authenticate a JWT, backend code decodes `X-Apigateway-Api-Userinfo` for user claims.
- [ ] Security enforcement does not depend solely on a load balancer or Google Cloud Armor in front of the gateway, because the gateway's `defaultHostname` (`*.gateway.dev`) cannot be disabled.
- [ ] Every quota-enforced operation requires an API key (`api_key: []`) in every security alternative, and the API's `managedService` is enabled and allowed on the API key in each consumer project.
- [ ] If MCP is enabled, `x-google-api-management.mcp.tools-list.security` names exactly one JWT or API key scheme (a JWT scheme is also in the root `security` list), and administrative endpoints are secured on REST in addition to `x-google-mcp-tool: false`.

## Resource Cleanup

To avoid ongoing charges when tearing down a test or staging environment, request human approval and delete the gateway, all API configs, and the API in dependency order:

```bash
gcloud api-gateway gateways delete {gateway_id} --location={region} --project={project_id}
gcloud api-gateway api-configs delete {config_id} --api={api_id} --project={project_id}
gcloud api-gateway apis delete {api_id} --project={project_id}
```

Delete the service account only if no other API config or gateway uses it. List the service account of every remaining API config in the project, and ask the user if other workloads use the account:

```bash
gcloud api-gateway api-configs list --project={project_id} --format="value(name,gatewayServiceAccount)"
```

If no remaining API config uses the account and the user confirms that no other workload uses it, delete it:

```bash
gcloud iam service-accounts delete {gateway_sa_name}@{project_id}.iam.gserviceaccount.com --project={project_id}
```

## Related skills

| Need | Skill |
| :--- | :--- |
| Write or migrate an OpenAPI spec, or fix an OpenAPI error from `api-configs create` | `api-gateway-openapi-spec-authoring` |
| Expose operations as MCP tools, or fix `/mcp` errors | `api-gateway-mcp-server` |
| Find why requests fail, including HTTP 401, 403, 429, and quota HTTP 500 errors | `api-gateway-troubleshooting` |
| Deploy or change the Cloud Run backend | `cloud-run-basics` |
| Put a load balancer, Cloud Armor, or a custom domain in front of the gateway | `google-cloud-global-frontend-configuration` |

If an API Gateway skill in this table is not installed, give the user this command to install the four API Gateway skills. Until it is installed, use the fallback in this skill.

```bash
npx skills add google/skills --skill api-gateway-mcp-server --skill api-gateway-backend-security-and-rate-limiting --skill api-gateway-openapi-spec-authoring --skill api-gateway-troubleshooting
```

For another skill in this table, give the user the same command with `--skill {skill_name}`.
