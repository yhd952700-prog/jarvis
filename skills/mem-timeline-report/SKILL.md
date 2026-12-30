---
name: mem-timeline-report
description: "Generate a \"Journey Into [Project]\" narrative report analyzing a project's entire development history from claude-mem's timeline. Use when asked for a timeline report, project history analysis, development journey, or fu"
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
  upstream_path: plugin/skills/timeline-report/SKILL.md
  extraction: 'SKILL.md only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

> **Jarvis gate:** Jarvis memory data face only; hooks/scripts/telemetry not extracted, no external upload, privacy scope respected.

# Timeline Report

Generate a comprehensive narrative analysis of a project's entire development history using claude-mem's persistent memory timeline.

## When to Use

Use when users ask for:

- "Write a timeline report"
- "Journey into [project]"
- "Analyze my project history"
- "Full project report"
- "Summarize the entire development history"
- "What's the story of this project?"

## Prerequisites

The claude-mem worker must be running. The project must have claude-mem observations recorded.

**Resolve the worker port and database path** once at the start. Reuse `$WORKER_PORT` for requests and `$TIMELINE_DB_PATH` for the Token Economics queries.

```bash
TIMELINE_INSTALL="$(node -e '
  const fs = require("node:fs"), path = require("node:path");
  const home = require("node:os").homedir();
  const windows = process.platform === "win32";
  function readSettings(dir) {
    try {
      const doc = JSON.parse(fs.readFileSync(path.join(dir, "settings.json"), "utf8").replace(/^\uFEFF/, ""));
      const env = doc?.env;
      return env && typeof env === "object" && !Array.isArray(env)
        && Object.keys(env).some(key => key.startsWith("CLAUDE_MEM_")) ? env : doc;
    } catch { return undefined; }
  }
  function expandHome(dir) {
    if (dir === "~") return home;
    if (dir.startsWith("~/") || (windows && dir.startsWith("~\\"))) return path.join(home, dir.slice(2));
    return dir;
  }
  // A relative setting depends on the worker cwd, not the report cwd.
  const isAbsolute = dir => path.isAbsolute(dir) && (path.sep === "/" || path.parse(dir).root.length > 1);
  const defaultDir = path.join(home, ".claude-mem");
  // The port comes from where the worker reads it: getWorkerSettingsPath() in
  // src/shared/worker-utils.ts uses CLAUDE_MEM_DATA_DIR or ~/.claude-mem, never the redirect.
  const portDir = expandHome(process.env.CLAUDE_MEM_DATA_DIR || defaultDir);
  let port = process.env.CLAUDE_MEM_WORKER_PORT || "";
  if (!port && isAbsolute(portDir)) {
    port = readSettings(portDir)?.CLAUDE_MEM_WORKER_PORT;
    // Keep the default in step with src/shared/install-port.ts.
    if (!port) {
      const uid = process.getuid?.();
      const folder = windows ? path.win32.resolve(portDir).toLowerCase() : path.resolve(portDir);
      const offset = uid === undefined
        ? require("node:crypto").createHash("sha256").update(folder, "utf8").digest().readUInt32BE(0) % 100
        : ((uid % 100) + 100) % 100;
      port = 37700 + offset;
    }
  }
  // The database follows the data directory: keep in step with src/shared/data-dir.ts.
  const configured = readSettings(defaultDir)?.CLAUDE_MEM_DATA_DIR;
  const dataDir = expandHome(process.env.CLAUDE_MEM_DATA_DIR || (typeof configured === "string" && configured) || defaultDir);
  const database = isAbsolute(dataDir) ? path.resolve(dataDir, "claude-mem.db") : "-";
  process.stdout.write(String(port) + "\n" + database);
')"
WORKER_PORT="${TIMELINE_INSTALL%%$'\n'*}"
TIMELINE_DB_PATH="${TIMELINE_INSTALL#*$'\n'}"
```

The worker port comes from `CLAUDE_MEM_WORKER_PORT`, then `settings.json` in `CLAUDE_MEM_DATA_DIR` or `~/.claude-mem` (where the worker reads it), then the default worker-port calculation. The database comes from the data directory: `CLAUDE_MEM_DATA_DIR`, then the redirect in `~/.claude-mem/settings.json`, then `~/.claude-mem`. The database path is absolute so the report agent does not have to resolve it again in another working directory. If the data directory is relative, `TIMELINE_DB_PATH` is `-`: skip Token Economics. If `WORKER_PORT` is empty (a relative `CLAUDE_MEM_DATA_DIR` and no `CLAUDE_MEM_WORKER_PORT`), ask for the active worker port before fetching the timeline; do not guess another installation.

## Workflow

### Step 1: Determine the Project Name

Ask the user which project to analyze if not obvious from context. The project name is typically the directory name of the project (e.g., "tokyo", "my-app"). If the user says "this project", use the name of the repository's root directory, or the current working directory's basename outside a git repository.

**Worktree Detection:** Before using the directory basename, check if the current directory is a git worktree. In a worktree, the data source is the **parent project**, not the worktree directory itself. Run:

```bash
# Compare at the repository root: from a subdirectory git prints one path absolute and the other relative.
repo_root=$(git rev-parse --show-toplevel 2>/dev/null)
repo_root=${repo_root:-$PWD}
git_dir=$(git -C "$repo_root" rev-parse --git-dir 2>/dev/null)
git_common_dir=$(git -C "$repo_root" rev-parse --git-common-dir 2>/dev/null)
if [ "$git_dir" != "$git_common_dir" ]; then
  # We're in a worktree — resolve the parent project name
  parent_project=$(basename "$(dirname "$git_common_dir")")
  echo "Worktree detected. Parent project: $parent_project"
else
  parent_project=$(basename "$repo_root")
fi
echo "$parent_project"
```

If a worktree is detected, use `$parent_project` (the basename of the parent repo) as the project name for all API calls. Inform the user: "Detected git worktree. Using parent project '[name]' as the data source."

### Step 2: Fetch the Full Timeline

Use Bash to fetch the complete timeline from the claude-mem worker API:

```bash
curl -s "http://localhost:${WORKER_PORT}/api/context/inject?project=PROJECT_NAME&full=true"
```

This returns the entire compressed timeline -- every observation, session boundary, and summary across the project's full history. The response is pre-formatted markdown optimized for LLM consumption.

**Token estimates:** The full timeline size depends on the project's history:
- Small project (< 1,000 observations): ~20-50K tokens
- Medium project (1,000-10,000 observations): ~50-300K tokens
- Large project (10,000-35,000 observations): ~300-750K tokens

If the response is empty or returns an error, the worker may not be running or the project name may be wrong. Try `curl -s "http://localhost:${WORKER_PORT}/api/search?query=*&limit=1"` to verify the worker is healthy.

### Step 3: Estimate Token Count

Before proceeding, estimate the token count of the fetched timeline (roughly 1 token per 4 characters). Report this to the user:

```
Timeline fetched: ~X observations, estimated ~Yk tokens.
This analysis will consume approximately Yk input tokens + ~5-10k output tokens.
Proceed? (y/n)
```

Wait for user confirmation before continuing if the timeline exceeds 100K tokens.

### Step 4: Analyze with a Subagent

> Continued in references/overflow.md
