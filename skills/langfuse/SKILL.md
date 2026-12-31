---
name: langfuse
description: "Interact with Langfuse and access its documentation: tracing, monitoring, creating datasets, running experiments, and evaluating AI applications. Use when needing to (1) query or modify Langfuse data, (2) look up Langfuse documentation, concepts, integration guides, a feature or SDK usage, or (3) do any AI engineering task (AI observability, prompt engineering/management, evaluation and evaluator management, experime"
license: MIT
source_tier: third_party
category: data
capabilities: []
allowed-tools: []
metadata:
  upstream_repo: "langfuse/skills"
  upstream_commit: e2b82c9d6b83520c1cba5476c98b3f9973f0d42d
  upstream_path: skills/langfuse/SKILL.md
  extraction: 'SKILL.md + references/*.md only; scripts/agents/assets/host references stripped; see skills/NOTICE.md'
---

> **Jarvis gate:** Read-only/docs first via connect-apps/vault; live data/dataset/prompt/eval changes and spend Hughes-approved; keys never printed, Space isolation.

# Langfuse

This skill helps you use Langfuse effectively across all common workflows: instrumenting applications, migrating prompts, debugging traces, and accessing data programmatically.

## Core Principles

Follow these principles for ALL Langfuse work:

1. **Documentation First**: NEVER implement based on memory. Always fetch current docs before writing code (Langfuse updates frequently) See the section below on how to access documentation.
2. **MCP or CLI for Data Access**: When querying/modifying Langfuse data, use the tools of the Langfuse project MCP server. If it is not connected, offer to set it up. Use `@langfuse/cli` only if the MCP server can't be connected. A use-case reference may specify a different interface. See the section below on data access.
3. **Best Practices by Use Case**: Read the relevant reference below use-case-specific guidelines before asking the user for more details or implementing.
4. **Use latest Langfuse versions**: Unless the user specified otherwise or there's a good reason, always use the latest version of Langfuse SDKs/APIs. Even if you're only creating a plan for another agent to execute, be explicit about the exact version to use.
5. **If you guide the user through UI** and are unsure about a label or location, inspect the user’s screenshots or ask to see the relevant screen. Do not assume UI labels have the exact same names as API, SDK, or CLI fields.


## Use case specific references

- instrumenting an existing function/application or a coding agent: references/instrumentation.md
- creating or getting to a good (evaluation) dataset to measure quality or test for regressions in AI systems: references/create-dataset.md
- migrating prompts from a codebase into Langfuse: references/prompt-migration.md
- creating a prompt or changing any part of an existing prompt, including small edits and debugging/tuning: references/prompt-engineering.md
- setting up evals when the user needs to identify gaps across signal capture, monitoring, and evaluator metrics ("I have traces, how do I set up evals?"): references/setting-up-evals.md
- capturing user feedback signals (explicit ratings, behavioral events, conversation signals, task outcomes) as scores: references/user-feedback.md
- creating or maintaining dashboards, charts, formulas, and Markdown widgets, including adapting them after tracing changes: references/dashboards.md
- further tips on using the Langfuse CLI: references/cli.md
- preparing a Langfuse project for the v4 platform migration: references/v4-project-migration.md
- calibrating a new or existing LLM-as-a-Judge against labeled examples, iterating on its prompt, and deploying the approved judge: references/judge-calibration.md
- systematic error analysis when requested directly or eval setup still lacks concrete failure modes after agent-led trace inspection: references/error-analysis.md
- exploring or troubleshooting Langfuse Topics maps to find what users do with an application and where it breaks: references/topics.md
- writing or improving a custom Topics facet prompt: references/topic-facet-prompts.md
- setting up CI/CD experiment gates with `langfuse/experiment-action`: references/ci-cd.md
- optimizing the cost of an LLM application or AI agent: references/cost-optimization.md
- submitting feedback about this skill: references/skill-feedback.md


## 1. Langfuse Data Access

### Via MCP

Discover the server's tools and input schemas at the start of the task rather than assuming a fixed tool list. An organization-level key reaches several projects, so select the project the task concerns before reading or writing. Fall back to the CLI for an operation the MCP server does not offer.

If the server is not connected and your client supports MCP, offer once to set it up. The server is at `https://cloud.langfuse.com/api/public/mcp`. Swap `cloud` for [other regions](https://langfuse.com/security/data-regions), or use the self-hosted address with `/api/public/mcp`. Setup snippets are at https://mcp.reference.langfuse.com.

### Via CLI

Use the `@langfuse/cli` to interact with the full Langfuse REST API from the command line. Run via npx (no install required):

Start by discovering the schema and available arguments:

```bash
# List all resources
npx @langfuse/cli api help

# List actions for a resource
npx @langfuse/cli api <resource> --help

# Show args/options for a specific action
npx @langfuse/cli api <resource> <action> --help

# Machine-readable schema of every command
npx @langfuse/cli api schema --json
```

The official Langfuse CLI is the npm package `@langfuse/cli`. Do not run `pip install langfuse-cli`: the deprecated `langfuse-cli` on PyPI is a separate third-party tool that installs a command named `lf`, and it does not talk to Langfuse the way the commands in this skill do.

#### Credentials

Set environment variables before making calls:

```bash
export LANGFUSE_PUBLIC_KEY=pk-lf-...
export LANGFUSE_SECRET_KEY=sk-lf-...
export LANGFUSE_BASE_URL=https://cloud.langfuse.com # example for EU cloud. For US cloud it's us.cloud.langfuse.com, and can also be a self-hosted URL. The server must always be specified in order to access Langfuse.
```
If `LANGFUSE_BASE_URL` is used instead of `LANGFUSE_HOST`, run `export LANGFUSE_HOST="$LANGFUSE_BASE_URL"`.
If not set, ask the user to set them in their shell or a `.env` file. Keys are found in the Langfuse project under Settings -> API Keys; the user should create a project API key pair there. If they do not have a Langfuse account yet, share that they can create one for free at `https://langfuse.com/cloud`. Do not ask them to paste keys into chat for security reasons.

#### Detailed CLI Reference

For common workflows, tips, and full usage patterns, see [references/cli.md](references/cli.md).

## 2. Langfuse Documentation

Three methods to access Langfuse docs, in order of preference. **Always prefer your application's native web fetch and search tools** (e.g., `WebFetch`, `WebSearch`, `mcp_fetch`, etc.) over `curl` when available. The URLs and patterns below work with any fetching method — the `curl` examples are just illustrative.

When working with self-hosted Langfuse, prefer the [API reference served by the deployment](https://langfuse.com/faq/all/self-hosting-api-reference) so it matches the installed version.

### 2a. Documentation Index (llms.txt)

Fetch the full index of all documentation pages:

```bash
curl -s https://langfuse.com/llms.txt
```

Returns a structured list of every doc page with titles and URLs. Use this to discover the right page for a topic, then fetch that page directly.

Alternatively, you can start on `https://langfuse.com/docs` and explore the site to find the page you need.

### 2b. Fetch Individual Pages as Markdown

> Continued in `references/overflow.md` (extracted overflow beyond the 8000-char budget).
