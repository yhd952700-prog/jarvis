
   - Use the spec file in the user's repository. If there is no file, find the active API config of the gateway:
     ```bash
     gcloud api-gateway gateways describe {gateway_id} --location={region} --project={project_id} --format="value(apiConfig)"
     ```
   - The output is `projects/{project}/locations/global/apis/{api_id}/configs/{config_id}`. Print the spec of that config:
     ```bash
     gcloud api-gateway api-configs describe {config_id} --api={api_id} --project={project_id} --view=FULL \
       --format="value(openapiDocuments[0].document.contents)" | tr '_-' '/+' | base64 --decode
     ```
   - gcloud prints the contents in URL-safe base64, so `tr` changes two characters before `base64 --decode`. If the config has more than one OpenAPI document, change `[0]` to `[1]`, `[2]`, and so on.
2. **Write or fix the spec:**
   - If the user only wants to fix a failed OpenAPI 2.0 spec and does not want to migrate it, keep it in OpenAPI 2.0. Fix it with the error table, and run the validator in step 3 without `--openapi3-only`.
   - For an OpenAPI 2.0 spec that you migrate, follow [OpenAPI 2.0 to 3.x Migration](references/openapi-2-to-3-migration.md), and compare your result with its complete converted example.
   - For a new spec, start from the template in [Extensions and Limits](references/openapi-3-extensions-and-limits.md#new-spec-template).
   - Set `openapi` to a 3.0.x or 3.1.x version. The examples use `3.0.4`. In OpenAPI 3.1, give each schema one `type`. **Rationale:** API Gateway rejects a type list such as `type: ["string", "null"]`.
   - Give every operation a unique `operationId` and a `responses` object, use only local `$ref` values, and do not use a YAML alias to a mapping or a sequence. **Rationale:** API Gateway rejects an operation without `operationId` or `responses`, two `operationId` values that give the same method name, such as `getItem` and `get-Item`, a `$ref` to a URL or to a file that the API config does not include, and such an alias. In OpenAPI 2.0, API Gateway rejects a file `$ref` also when the API config includes the file.
   - If the API uses MCP, use the `api-gateway-mcp-server` skill for the MCP extensions. Keep all MCP operations in one document. The MCP endpoint `/mcp` stays at the host root, and the `servers` base path does not change it.
3. **Run the deterministic validation loop on every spec that you write or change, before you answer or create the API config:**
   ```bash
   ```
   - The script path is relative to the directory of this skill. If you only return the spec in your reply, write it to a temporary file, and run the script on that file before you answer.
   - Repeat `--spec` for each document of an API config. `--openapi3-only` makes the script fail a spec that you did not convert to OpenAPI 3.x. Use it for every OpenAPI 3.x spec and every migration. Leave it out only for an OpenAPI 2.0 spec that the user keeps in 2.0. The script then checks it with the OpenAPI 2.0 rules.
   - The JSON output has `openapi_version` and a `findings` list. Each finding has `rule`, `severity`, `message`, `location`, `file`, and `doc`.
   - If the script exits with code `1` (`"status": "FAIL"`), fix every error in `{spec_file}`, and run the script again. Continue until it exits with code `0` (`"status": "PASS"`).
   - If the script exits with code `2`, fix the file path or the YAML/JSON syntax error that stderr shows, or install PyYAML.
   - Read every warning, such as a backend without `pathTranslation`, a quota on an operation without an API key, or `allowCors`. Fix it, or tell the user why you keep it.
   - The script does not check every rule. A PASS means that it found none of the API Gateway problems that this skill describes. It does not check general OpenAPI validity, such as a `$ref` to a schema that does not exist. **Rationale:** only `api-configs create` in step 5 shows that API Gateway accepts the spec. Do not tell the user that the spec deploys because the script passed.
4. **Summarize the spec for the user, and get approval before you deploy.** State each of these points:
   - Each OpenAPI 2.0 extension that you moved or removed, such as `x-google-allow`, which OpenAPI 3.x does not support. Also state each other change, such as an added `operationId` or a fixed address.
   - The `pathTranslation` of each backend (`backend_path_translation` in the script output), and each operation whose path parameters now go to the backend as query parameters (`path_parameters_as_query`). With `APPEND_PATH_TO_ADDRESS`, the backend also receives the base path.
   - Which operations need a JWT or an API key, which backends receive an ID token and with which audience, and that API Gateway does not check OAuth scopes.
   - The quota metrics and limits, and that each metric name matches the current API config.
5. **Create a new API config and update the gateway** (request human approval before you update a production gateway):
   ```bash
   gcloud api-gateway api-configs create {new_config_id} \
     --api={api_id} \
     --openapi-spec={spec_file} \
     --backend-auth-service-account={gateway_sa_email} \
     --project={project_id}

   gcloud api-gateway gateways update {gateway_id} \
     --api={api_id} \
     --api-config={new_config_id} \
     --location={region} \
     --project={project_id}
   ```
   - For a new gateway, run `gcloud api-gateway gateways create {gateway_id}` with the same flags instead of `gateways update`. `api-configs create` creates the API if it does not exist.
   - If an operation requires an API key, enable the managed service of the API. Get its name with `gcloud api-gateway apis describe {api_id} --project={project_id} --format="value(managedService)"`, and then run `gcloud services enable {managed_service} --project={project_id}`. Also enable it in each project that creates API keys for the API.
   - Use a new config ID for each change, because you cannot change the spec of an existing API config.
   - Run one `api-configs create` at a time for each API, and wait for it to finish. A large API config can take up to ten minutes to create.
   - If `api-configs create` fails, find the error text in [API Config Errors](references/api-config-errors.md), fix the spec, and go back to step 3. For a service account, IAM, or concurrency error, use the `api-gateway-troubleshooting` skill. If it is not installed, read the [troubleshoot page](https://docs.cloud.google.com/api-gateway/docs/troubleshoot.md), but do not grant the Editor role.
   - Keep the previous API config until the new one serves traffic. To roll back, run `gateways update` with the previous config ID.
6. **Verify the gateway:**
   - Run `gcloud api-gateway gateways describe {gateway_id} --location={region} --project={project_id} --format="value(state,defaultHostname)"`, and wait until the state is `ACTIVE`.
   - Send a request to each changed path at `https://{default_hostname}{base_path}{path}`, with the credential that the operation requires. Check that the backend receives the path and parameters that you expect.
   - An HTML `404 Page not found` means that the gateway is not ready. Check that the last create or update finished, and retry before you change the config. During a gateway update, some requests can still reach the previous API config. A JSON 404 (`The current request is not defined by this API.`) means that the active API config does not define the path.
   - For a 401, 403, 429, or 5xx response, or a timeout, after the deploy, use the `api-gateway-troubleshooting` skill. If it is not installed, read the [troubleshoot page](https://docs.cloud.google.com/api-gateway/docs/troubleshoot.md). Do not grant the Editor role, and do not make the backend public, even if the page suggests it.

## Pre-Deployment Checklist

For an OpenAPI 2.0 spec that the user keeps in 2.0, check only the last item, and check each changed setting against [API Config Errors](references/api-config-errors.md).

- [ ] `openapi` is `3.0.x` or `3.1.x`, and the spec has no OpenAPI 2.0 extension, such as `x-google-management`, `x-google-endpoints`, `x-google-api-name`, `x-google-allow`, or `x-google-issuer` on a security scheme.
- [ ] `x-google-api-management.backends` defines every backend, every `x-google-backend` is a string that names one, and no path item sets `x-google-backend`.
- [ ] Every backend sets `pathTranslation`.
- [ ] Every operation has a unique `operationId` and a `responses` object, and each path variable has a parameter with `in: path` and `required: true`.
- [ ] Every `x-google-quota` is on an operation that requires an API key, and every metric name matches the current API config.
- [ ] At most one `servers` entry has `x-google-endpoint`, and its URL has no custom port.

## Resource Cleanup

To avoid ongoing charges when you tear down a test environment, request human approval, and delete the resources in dependency order:

```bash
gcloud api-gateway gateways delete {gateway_id} --location={region} --project={project_id}
gcloud api-gateway api-configs delete {config_id} --api={api_id} --project={project_id}
gcloud api-gateway apis delete {api_id} --project={project_id}
```

## Related skills

| Need | Skill |
| :--- | :--- |
| Expose operations as MCP tools, or fix `/mcp` errors | `api-gateway-mcp-server` |
| Set up API keys, JWT providers, backend lockdown, or quota limits, and check quota metrics before `api-configs create` | `api-gateway-backend-security-and-rate-limiting` |
| Find why requests fail after the deploy, or fix a service account, IAM, or concurrency error from `api-configs create` | `api-gateway-troubleshooting` |

If an API Gateway skill in this table is not installed, give the user this command to install the four API Gateway skills. Until it is installed, use the fallback in this skill.

```bash
npx skills add google/skills --skill api-gateway-mcp-server --skill api-gateway-backend-security-and-rate-limiting --skill api-gateway-openapi-spec-authoring --skill api-gateway-troubleshooting
```
