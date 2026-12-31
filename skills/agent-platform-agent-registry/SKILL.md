---
name: agent-platform-agent-registry
description: "Manages Google Cloud Agent Registry (agentregistry.googleapis.com) resources using gcloud CLI and Kubernetes manifests, including agents, MCP servers, endpoints, services, bindings, AI applications, skills and skill revisions,"
version: 1.0.0
author: Google
license: Apache-2.0
source_tier: third_party
category: cloud
capabilities: []
allowed-tools: []
metadata:
  upstream_repo: "google/skills"
  upstream_snapshot: "2026-12-30"
  upstream_path: skills/cloud/agent-platform-agent-registry/SKILL.md
  extraction: 'docs only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

# Google Cloud Agent Registry


## Usage Attribution

**MUST READ**: Before executing any `gcloud`, REST API, or MCP command, you MUST read and follow the instructions in [Usage Attribution](references/attribution.md).

## Workflow

1. **Resolve session context** — at the start of each session, silently run:
   ```bash
   gcloud config get-value project 2>/dev/null
   gcloud config get-value compute/region 2>/dev/null
   ```
   Store the results as `SESSION_PROJECT` and `SESSION_LOCATION` and use them as defaults.
2. **Parse** the user's request to identify the target resource and action.
3. **Construct** the `gcloud` command or Kubernetes manifest using session defaults. See [gcloud Command Reference](references/gcloud-command.md) for full flag synopses, command summary tables, and 60+ natural-language-to-command examples.
4. **Documentation Fallback** — if a user asks about a feature, flag, schema, or error message not covered in this skill, query the `developerknowledge` MCP server or public `.md` documentation (see [Documentation Fallback](#documentation-fallback-developerknowledge-mcp-server)).
5. **Approval**:
   - **Read-only commands** (`list`, `describe`, `search`, `get-iam-policy`): Execute immediately without asking for approval.
   - **Mutating commands** (`create`, `delete`, `update`, `deploy`, `set-iam-policy`, `add-iam-policy-binding`, `remove-iam-policy-binding`): Display the exact command and ask: _"Ready to run this command? (yes/no)"_
   - **Multi-task requests**: Always output the commands for **every** requested task in the same response before asking for approval.
6. **Execute** and display the output.

## Prerequisites, Auth, Billing, Region & IAM Permissions

- **Cloud SDK**: Requires `gcloud` **560.0.0+** (`beta` **2026.03.09+** for Cloud Run automatic registration; ensure `gcloud` is up to date for GA `gcloud agent-registry skills`). Do **not** install or update tools or packages on the host without explicit user approval; if `gcloud` is missing, share `https://docs.cloud.google.com/sdk/docs/install-sdk.md` and fall back to `.md` documentation.
- **Billing & Pricing**: The target project must be linked to an active Google Cloud Billing account. For Cloud Run, GKE, or Vertex AI pricing, direct users to `https://cloud.google.com/pricing`.
- **Region & Location Availability**: Configure a default region (`gcloud config set compute/region us-central1`) and verify supported regions at `https://docs.cloud.google.com/agent-registry/locations.md` and `https://cloud.google.com/about/locations` (note: Skills only support `global`, `us`, or `eu`).
- **Authentication**: Check active credentials first with `gcloud auth list`. Because `gcloud auth login` and `gcloud auth application-default login` launch interactive browser flows and stop responding in non-interactive shells, **never** execute them directly — if unauthenticated, ask the user to run `gcloud auth login` (for CLI sessions) or `gcloud auth application-default login` (for local Python ADK Application Default Credentials) in their own terminal, or configure `GOOGLE_APPLICATION_CREDENTIALS`.

```bash
# Check active authentication status first (read-only)
gcloud auth list

# If unauthenticated, ask the user to run these interactively in their terminal:
# gcloud auth login
# gcloud auth application-default login
gcloud config set project PROJECT_ID
gcloud config set compute/region us-central1
gcloud services enable agentregistry.googleapis.com
```

| Role | Access Level |
|------|--------------|
| `roles/agentregistry.admin` | Full administrative access across all Agent Registry resources, including bindings, skill scan findings, and resource-level IAM policies (`aiApplications.{getIamPolicy,setIamPolicy}` and `skills.{getIamPolicy,setIamPolicy}`) |
| `roles/agentregistry.editor` | Register and update agents, MCP servers, endpoints, services, skills, skill revisions, and AI Applications (excludes bindings, scan findings, and IAM policy mutations) |
| `roles/agentregistry.viewer` | Read-only access (`get`, `list`, `search`) to agents, MCP servers, endpoints, services, bindings, skills, skill revisions, publishers, and AI Applications |
| `roles/agentregistry.user` | **Agent Registry User** — least-privilege GA role granting read-only viewer access across Agent Registry plus permissions to create, update, and delete standalone skills, skill revisions, and scanning settings without edit access to agents, MCP servers, or endpoints |
| `roles/run.admin` + `roles/apphub.admin` + `roles/iam.serviceAccountUser` | Deploy or update Cloud Run services and jobs with `--functional-type` and `--identity-type` |
| `roles/resourcemanager.editor` | Create and update `BoundaryConfig`, `CapabilityConfig`, and `Boundary` on the parent folder or organization |
| `roles/resourcemanager.viewer` | Read `BoundaryConfig`, `CapabilityConfig`, and `Boundary` resources |
| `roles/resourcemanager.tagUser` | Bind or unbind tag values (`tags bindings create/delete`) on projects |
| `roles/owner` or `roles/editor` | Required on a candidate Bring-Your-Own project to associate it as a Management Project |

---

## Resource Types & Registration

- **Manual Registration (`services create`)**: `gcloud agent-registry services create` creates a writable `Service` resource to manually register external or cross-project `Agent`, `McpServer`, and `Endpoint` resources in Agent Registry, and automatically projects a corresponding read-only `Agent`, `McpServer`, or `Endpoint` catalog entry (`agentregistry-{ID}`, returned in `registryResource` on `services describe`) used for runtime discovery and IAP/Agent Gateway policies.

### 1. MCP Servers

If the user has not provided the MCP tool spec JSON yet, ask: _"Please paste the contents of your MCP server spec JSON file."_ and preview the command template using `'PASTE_MCP_SPEC_JSON_HERE'`:

```bash
# Register an MCP Server (mutating — ask for approval first)
gcloud agent-registry services create my-mcp-service \
  --location=us-central1 \
  --display-name="My MCP Server" \
  --description="Connects to an external MCP server" \
  --mcp-server-spec-type=tool-spec \
  --mcp-server-spec-content='PASTE_MCP_SPEC_JSON_HERE' \
  --interfaces='[{"protocolBinding": "jsonrpc", "url": "https://mcp.example.com/v1"}]'

# List Regional or Global MCP Servers (read-only — execute immediately)
gcloud agent-registry mcp-servers list --location=us-central1
gcloud agent-registry mcp-servers list --location=global
```

### 2. Agents

For A2A agents, if the user has not pasted `agent_card.json` yet, ask: _"Please paste the contents of your `agent_card.json` file."_ and preview the command template using `'PASTE_AGENT_CARD_JSON_HERE'`:

```bash
# Register a Standard Agent (no-spec)
gcloud agent-registry services create my-custom-agent \
  --location=us-central1 \
  --display-name="My Custom Agent" \
  --description="Custom HTTP JSON agent" \
  --agent-spec-type=no-spec \
  --interfaces='[{"protocolBinding": "http-json", "url": "https://agent.example.com/v1"}]'

# Register an A2A Agent (a2a-agent-card)
gcloud agent-registry services create my-a2a-agent \
  --location=us-central1 \
  --display-name="My A2A Agent" \
  --description="Sample A2A Agent" \
  --agent-spec-type=a2a-agent-card \
  --agent-spec-content='PASTE_AGENT_CARD_JSON_HERE'

# List Regional or Global Agents
gcloud agent-registry agents list --location=us-central1
gcloud agent-registry agents list --location=global
```


> 其余上游内容见 references/overflow.md。
