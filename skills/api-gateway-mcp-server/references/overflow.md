
| Connect Google ADK (`McpToolset`) and discover in API hub / Agent Registry | `McpToolset` (`StreamableHTTPConnectionParams`) + API hub project attachment | No separate registration step is needed. After you attach the API Gateway project to API hub, the MCP server appears in API hub as `{your_api} (MCP)` and in Agent Registry automatically. | [ADK and API Hub Discovery](references/adk-and-api-hub-discovery.md) |
| Verify `/mcp` JSON-RPC lifecycle and troubleshoot `-32601` / `-32602` / `-32000` errors | `POST https://{default_hostname}/mcp` with `MCP-Protocol-Version: 2025-11-25` | Keep `/mcp` at the host root: a `servers` base path (such as `/v2`) applies to REST paths only, and `{basepath}/mcp` returns HTTP 404. Nest JSON request bodies under `params.arguments.body` (`{"body": {...}}`). NEVER combine `x-google-api-management.mcp` with `x-google-model-router` in one config. **Rationale:** API Gateway does not allow MCP and model routing in the same API config. | [MCP Verification and Troubleshooting](references/mcp-limitations-and-troubleshooting.md) |

## Execution Workflow and Validation Loop

1. **Upgrade and annotate the OpenAPI 3.x specification:**
   - For the general OpenAPI 2.0 to 3.x conversion, use the `api-gateway-openapi-spec-authoring` skill, and then add the MCP settings with this skill. If that skill is not installed, use the [General Conversion Fallback](references/openapi-v2-to-v3-mcp-migration.md#general-conversion-fallback). The [Complete Converted Example](references/openapi-v2-to-v3-mcp-migration.md#complete-converted-example) shows a finished MCP spec with a Google ID token scheme.
   - Follow [OpenAPI 2.0 to 3.x Migration](references/openapi-v2-to-v3-mcp-migration.md) and [OpenAPI Agent Tool Optimizer](references/openapi-agent-tool-optimizer.md) to set `openapi` to a 3.0.x or 3.1.x version (the examples use `3.0.4`), remove unsupported OpenAPI 2.0 fields (`x-google-allow`), define `x-google-api-management.backends`, configure `x-google-api-management.mcp.tools-list.security` with exactly one JWT or API key scheme (add a JWT scheme to the root `security` list too, in the same requirement object as any API key scheme), author `x-google-mcp-tool` descriptions stating *when and why* to invoke each tool, and opt out administrative routes (`x-google-mcp-tool: false`).
   - Set an explicit `pathTranslation` on each backend. In a migration, keep the OpenAPI 2.0 behavior: `APPEND_PATH_TO_ADDRESS` for a root backend, and `CONSTANT_ADDRESS` for an operation-level backend. For a new spec, if you do not know which value the backend expects, ask the user.
   - Give every operation a backend at the root or operation level, also each operation with `x-google-mcp-tool: false`.
   - Before you deploy, give the user a short summary that states each of these points, and get approval:
     - MCP is not supported for OpenAPI 2.0, so you converted the spec to OpenAPI 3.x.
     - Which operations you exposed as tools, and which you opted out with `x-google-mcp-tool: false`. Opted-out operations stay on REST.
     - If `tools/list` uses a JWT scheme, the root `security` entry makes every REST operation without its own `security` require the JWT. The gateway rejects REST callers without it.
     - The MCP endpoint is `https://{default_hostname}/mcp`, at the host root even when the spec sets a `servers` base path.
     - The limits that apply: only `GET`, `POST`, `PUT`, `PATCH`, and `DELETE` operations can be tools, a gateway serves at most 1,000 tools, request parameters must be primitive types, API Gateway rejects complex nested schemas and OpenAPI 3.1 type lists (such as `type: ["string", "null"]`) when you create the API config, tools cannot return `HTTP 204`, and MCP is stateless with UTF-8 text responses only.
   - Give the same points when the user only asks for the converted spec or for advice, without a deploy.
2. **Run the deterministic OpenAPI validation loop before creating the API config:**
     ```bash
     ```
   - The script prints a JSON report: `status`, `errors`, `warnings`, and `findings` (each with `rule`, `severity`, `message`, `location`, `file`, and `doc`). If MCP is on, the report also lists `exposed_tool_count` and `exposed_tools`. Check that `exposed_tools` lists only the operations that agents must use.
   - If the script exits with code `1` (`status: "FAIL"`), fix every reported error in `{candidate_openapi_spec}` (such as an OpenAPI 2.0 spec, OpenAPI 2.0 extensions such as `x-google-allow`, an inline `x-google-backend` object, path-level `x-google-mcp-tool`, an undefined backend name, an operation without a backend, an operation without an `operationId`, a tool without a description, an invalid or duplicate tool name, a header parameter with the reserved `x-google-` prefix, a `tools-list.security` map with two or more schemes, a `tools-list.security` scheme that is not an `oauth2` JWT or `apiKey` scheme, MCP settings in more than one document of the API config, a JWT `tools-list.security` scheme missing from the root `security` list, alternative (OR) security requirements in which only some alternatives have the API key, or `x-google-model-router` in any document of an API config that uses MCP). Re-run the script until it exits with code `0` (`status: "PASS"`). If it exits with code `2`, fix the file path or the YAML syntax error, or install PyYAML.
   - Read every warning (such as an `HTTP 204` response, a request parameter that is not a primitive type, a `HEAD`, `OPTIONS`, or `TRACE` operation that opts in to MCP (API Gateway skips it), operations that an `mcp` object exposes by default, an open `tools/list` (no `tools-list.security`, or an empty map `{}`), or a backend without `pathTranslation`). Fix it, or tell the user why you keep it.
   - A PASS does not prove that API Gateway accepts the spec. Only `gcloud api-gateway api-configs create` does.
3. **Create the API (if new), create the API config, deploy the gateway, and enable the managed service (request human approval before updating a production gateway):**
   ```bash
   gcloud api-gateway apis create {api_id} --project={project_id}

   gcloud api-gateway api-configs create {config_id} \
     --api={api_id} \
     --openapi-spec={candidate_openapi_spec} \
     --backend-auth-service-account={gateway_sa_name}@{project_id}.iam.gserviceaccount.com \
     --project={project_id}

   gcloud api-gateway gateways update {gateway_id} \
     --api={api_id} \
     --api-config={config_id} \
     --location={region} \
     --project={project_id}

   gcloud services enable $(gcloud api-gateway apis describe {api_id} --project={project_id} --format="value(managedService)") --project={project_id}
   ```
    *(For a brand-new gateway, run `gcloud api-gateway gateways create {gateway_id} ...` instead of `gateways update`).*
   - Run one `api-configs create` at a time per API. Wait for it to finish before you start the next one, because API Gateway creates only one config for an API at a time. A complex API config can take up to ten minutes to create.
   - If clients use API keys from other projects, enable the managed service in each of those projects too. API Gateway rejects an API key unless the API is enabled in the project that created the key. For other API key setup, use the `api-gateway-backend-security-and-rate-limiting` skill. If it is not installed, see [Authenticate with API keys](https://docs.cloud.google.com/api-gateway/docs/authenticate-api-keys.md).
4. **Verify the JSON-RPC 2.0 lifecycle and connect ADK / API hub:**
   - Send every probe to `https://{default_hostname}/mcp`, even when the spec sets a `servers` base path.
   - An HTML `404 Page not found` means that the gateway may not be deployed correctly, or that the last create or update did not finish. Check that the gateway state is `ACTIVE` and that the last create or update finished, and retry before you change the config. During a gateway update, some requests can still reach the previous API config. A JSON 404 (`The current request is not defined by this API.`) means that the active config does not define the path.
   - If REST requests return HTTP 401, 403, or 5xx errors, use the `api-gateway-troubleshooting` skill. If it is not installed, use the tables in [MCP Verification and Troubleshooting](references/mcp-limitations-and-troubleshooting.md#json-rpc-and-http-error-diagnosis-on-mcp).
   - If `tools/list` requires a JWT, mint a Google ID token whose audience is in `x-google-auth.audiences`: `gcloud auth print-identity-token --impersonate-service-account={caller_sa_email} --audiences={jwt_audience}`. If `tools/list` requires an API key, send it in the `x-api-key` header.
   - Run the `initialize`, `notifications/initialized`, `tools/list`, and `tools/call` verification probes in [MCP Verification and Troubleshooting](references/mcp-limitations-and-troubleshooting.md).
   - Connect Google ADK (`McpToolset`) and verify automatic catalog discovery in Apigee API hub (`{your_api} (MCP)`) and Agent Registry using [ADK and API Hub Discovery](references/adk-and-api-hub-discovery.md).

## Pre-Deployment Checklist

- [ ] Specification version is `openapi: 3.0.x` or `3.1.x` (not `swagger: "2.0"`), omits `x-google-allow`, and does not contain `x-google-model-router`.
- [ ] Every operation has an `operationId` and a backend, and all MCP operations are in one OpenAPI document.
- [ ] Each backend sets an explicit `pathTranslation`.
- [ ] `x-google-api-management.mcp.tools-list.security` names exactly one scheme: an `oauth2` JWT scheme with `x-google-auth` that the root `security` list also references, or an `apiKey` scheme with `in: header` and `name: x-api-key`. If it is missing, the user accepts an open `tools/list`. Do not write an empty map (`{}`), because it also leaves `tools/list` open.
- [ ] If `tools/list` uses a JWT scheme, the user knows that REST operations without their own `security` now require that JWT.
- [ ] Administrative, health-check, and `HTTP 204` endpoints are opted out with `x-google-mcp-tool: false`, and opted-out admin paths remain protected on REST.
- [ ] MCP clients call `https://{default_hostname}/mcp` (not `{basepath}/mcp`), nest `tools/call` JSON request bodies inside `params.arguments.body`, and send `MCP-Protocol-Version: 2025-11-25`.

## Resource Cleanup

To avoid ongoing charges when tearing down a test or staging environment, request human approval and delete the gateway, API config, and API in dependency order:

```bash
gcloud api-gateway gateways delete {gateway_id} --location={region} --project={project_id}
gcloud api-gateway api-configs delete {config_id} --api={api_id} --project={project_id}
gcloud api-gateway apis delete {api_id} --project={project_id}
```

Delete the service account only if no other API config or gateway uses it. If you are not sure, ask the user. Then delete it:

```bash
gcloud iam service-accounts delete {gateway_sa_name}@{project_id}.iam.gserviceaccount.com --project={project_id}
```

## Related skills

| Need | Skill |
| :--- | :--- |
| Convert an OpenAPI 2.0 spec to 3.x, write a spec without MCP, or fix an OpenAPI error from `api-configs create` | `api-gateway-openapi-spec-authoring` |
| Set up API keys, JWT, backend lockdown, or quotas, and check quota metrics before `api-configs create` | `api-gateway-backend-security-and-rate-limiting` |
| Find why REST requests through the gateway fail (4xx, 5xx, timeouts) | `api-gateway-troubleshooting` |
| Deploy or change the Cloud Run backend | `cloud-run-basics` |

If an API Gateway skill in this table is not installed, give the user this command to install the four API Gateway skills. Until it is installed, use the fallback in this skill.

```bash
npx skills add google/skills --skill api-gateway-mcp-server --skill api-gateway-backend-security-and-rate-limiting --skill api-gateway-openapi-spec-authoring --skill api-gateway-troubleshooting
```

For another skill in this table, give the user the same command with `--skill {skill_name}`.
