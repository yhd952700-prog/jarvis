---
name: mem-search
description: "Search persistent cross-session memory in three steps: search, timeline, then selected observations."
version: 1.0.0
author: claude-mem contributors
license: Apache-2.0
source_tier: third_party
category: memory
capabilities: []
allowed-tools: []
metadata:
  upstream_repo: "thedotmack/claude-mem"
  upstream_commit: 49cca10182ae44e64a6064c76c9c81d0634b055c
  upstream_path: plugin/skills/mem-search/SKILL.md
  extraction: 'SKILL.md only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

> **Jarvis gate:** Jarvis memory data face only; hooks/scripts/telemetry not extracted, no external upload, privacy scope respected.

# Smart Search (Default)

Search past work across all sessions. Use the original three-step mem-search workflow by default: search → timeline → selected get_observations. Reason about the index and context before choosing details. Do not use auto or guided modes.

## Runtime and Tool Names

The examples below use the local worker tools. Native Pi and DSH integrations
name the same three steps `mem_search`, `mem_timeline`, and
`mem_get_observations`. Native OpenCode uses `claude_mem_search`,
`claude_mem_timeline`, and `claude_mem_get_observations`. CMEM Pro uses `memory_search`, `timeline`, and
`get_observations`; use the parameter names advertised by that connection.

A self-hosted server runtime uses the same three steps: `search`, `timeline`,
and `get_observations`, scoped to the configured server project. Server
observation IDs are strings. Set `projectId` only when selecting another
authorized server project. Dumb search is unavailable in server runtime. A direct self-hosted `/v1/mcp`
connection instead requires `projectId` on each call and `anchorId` for its
timeline. CMEM Pro also uses `anchorId` for timeline context, and uses
`get_summaries` when the selected index rows are session summaries. Follow the
active connection’s advertised schema.

## When to Use

Search Claude-Mem first for each new question that needs a lookup, including follow-ups. Before searching files, code, apps, the web or other memory, finish Smart search: review the index, inspect the timeline around relevant hits, then read selected details. Respect user exclusions and keep secrets out of queries. Reuse results for the same question. If unavailable or no hits fit, continue with allowed sources. Verify current facts and check sources the user requests.

Examples include ordinary lookups like "Find the login handler" as well as questions about past work.

- "Did we already fix this?"
- "How did we solve X last time?"
- "What happened last week?"

## Layered Workflow (ALWAYS Follow)

**NEVER fetch full details without filtering first: an index row is ~50-100 tokens, about a tenth of a ~500-1,000-token record, so filtering decides how many records you fetch, not how large each one is.**

### Step 1: Search - Get Index with IDs

Use the `search` MCP tool:

```
search(query="authentication", limit=20, project="my-project")
```

**Returns:** Table with IDs, timestamps, types, titles (~50-100 tokens/result)

```
| ID | Time | T | Title | Read |
|----|------|---|-------|------|
| #11131 | 3:48 PM | 🟣 | Added JWT authentication | ~75 |
| #10942 | 2:15 PM | 🔴 | Fixed auth token expiration | ~50 |
```

**Parameters:**

- `query` (string) - Search term
- `limit` (number) - Max results, default 20, max 100
- `project` (string) - Project name filter
- `includeTranscripts` (boolean, optional, local worker only) - Include archived events after weak matches, or set false to skip the archive even on a miss
- `type` (string, optional) - "observations", "sessions", or "prompts"
- `obs_type` (string, optional) - Comma-separated: bugfix, feature, decision, discovery, change
- `dateStart` (string, optional) - YYYY-MM-DD, ISO timestamp or epoch ms
- `dateEnd` (string, optional) - YYYY-MM-DD, ISO timestamp or epoch ms
- `offset` (number, optional) - Skip N results
- `orderBy` (string, optional) - "date_desc" (default), "date_asc", "relevance"

A date-only range includes the entire start and end days. Direct loopback requests use the worker's local calendar. Remote and forwarded requests use UTC days. To specify exact instants, include an offset or `Z` in each timestamp.

### Step 2: Timeline - Get Context Around Interesting Results

Use the `timeline` MCP tool:

```
timeline(anchor=11131, depth_before=3, depth_after=3, project="my-project")
```

Or find anchor automatically from query:

```
timeline(query="authentication", depth_before=3, depth_after=3, project="my-project")
```

**Returns:** `depth_before + 1 + depth_after` items in chronological order with observations, sessions, and prompts interleaved around the anchor.

**Parameters:**

- `anchor` (number or string, optional) - Observation ID to center around. In worker runtime, open a session summary hit like `#S42` with `timeline(anchor="S42")`. Only the selected summary shows saved details. Check whether its recorded next steps still apply. Never pass summary IDs to `get_observations`.
- `query` (string, optional) - Find anchor automatically if anchor not provided
- `depth_before` (number, optional) - Items before anchor, default 5, max 20
- `depth_after` (number, optional) - Items after anchor, default 5, max 20
- `project` (string) - Project name filter

### Step 3: Fetch - Get Full Details ONLY for Filtered IDs

Review titles from Step 1 and context from Step 2. Pick relevant IDs. Discard the rest.

Use the `get_observations` MCP tool:

```
get_observations(ids=[11131, 10942])
```

**ALWAYS use `get_observations` for 2+ observations - single request vs N requests.**

**Parameters:**

- `ids` (array of numbers, required) - Observation IDs to fetch
- `orderBy` (string, optional) - "date_desc" (default), "date_asc"
- `limit` (number, optional) - Max observations to return
- `project` (string, optional) - Project name filter

**Returns:** Complete observation objects with title, subtitle, narrative, facts, concepts, files (~500-1000 tokens each)

### Exceptional Follow-up: Raw Tool I/O - Only When Step 3 Was Not Enough

Observations are *summaries*. When the answer needs the literal bytes a tool
returned — the exact diff, the exact command output, the exact API response —
use the `get_tool_uses` MCP tool:

```
get_tool_uses(ids=["toolu_01ABC..."], project="my-project")
```

**Do not start here.** Raw tool bodies are unsummarized and can run to thousands
of tokens each; that is the whole reason claude-mem compresses them into
observations in the first place. Reach for this layer only after search /
timeline / get_observations pointed you at specific tool calls.

**Parameters:**

- `ids` (array, required) - Numeric `tool_uses` ids OR opaque `tool_use_id` strings
- `limit` (number, optional) - Max rows to return
- `project` (string, optional) - Project name filter
- `contentSessionId` (string, optional) - Restrict to one session

**Returns:** The stored `tool_input` / `tool_response` for those calls, plus the
tool name, session ids, and the observation each was folded into. Payloads over
64 KB were truncated on write and carry a `…[truncated: N bytes]` marker.

### Exceptional Follow-up: The Conversation Behind a Memory

When the answer depends on what was actually *said* (the user's exact words, a
correction, what the assistant promised), use the `get_transcript_segment` MCP
tool with an observation ID you already have:

```
get_transcript_segment(observation_id=11131, query="rollback")
```

**Do not start here.** Use it only after search / timeline / get_observations
pointed you at the observation.

**Parameters:**

- `observation_id` (number, required) - Observation whose turn to fetch
- `query` (string, optional) - Keep only the parts of that turn that mention these words
- `project` (string, optional) - Project name filter

Continued in references/overflow.md.
