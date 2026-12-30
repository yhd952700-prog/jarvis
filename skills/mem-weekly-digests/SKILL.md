---
name: mem-weekly-digests
description: "Generate a serial week-by-week narrative digest of a project's full claude-mem timeline. Splits the timeline into per-ISO-week files, then runs one consecutive subagent per week — each receiving the prior week's carry-fo"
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
  upstream_path: plugin/skills/weekly-digests/SKILL.md
  extraction: 'SKILL.md only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

> **Jarvis gate:** Jarvis memory data face only; hooks/scripts/telemetry not extracted, no external upload, privacy scope respected.

# Weekly Digests

Produce a serial, multi-chapter narrative digest of a project's complete claude-mem history. Differs from `timeline-report` (one long report) — this generates one digest *per ISO week*, with each subagent reading the prior week's carry-forward block so the story stays coherent.

**The chapter count equals the number of ISO weeks the timeline covers.** A project with 2 weeks of data produces 2 chapters; one with 30 weeks produces 30. There is no fixed length — count the weeks first, then drive the pipeline off that count.

## When to Use

Trigger when the user asks for:

- "Weekly digests"
- "Week-by-week story"
- "Serial timeline"
- "Story chapters of [project]"
- "Run a digest for each week"
- "Continue the story week by week"

If the user wants a single sweeping report, use `timeline-report` instead. This skill is for serial chapter format.

## Prerequisites

- claude-mem worker running
- Project has at least one ISO week of observations (the pipeline degenerates gracefully — even N=1 works)
- A clean output directory the user is comfortable writing into

**Resolve the worker port** (do this once, reuse `$WORKER_PORT`):

```bash
WORKER_PORT="${CLAUDE_MEM_WORKER_PORT:-$(node -e '
  const fs = require("node:fs"), path = require("node:path");
  const home = require("node:os").homedir();
  const windows = process.platform === "win32";
  let dir = process.env.CLAUDE_MEM_DATA_DIR || path.join(home, ".claude-mem");
  if (dir === "~") dir = home;
  else if (dir.startsWith("~/") || (windows && dir.startsWith("~\\"))) {
    dir = path.join(home, dir.slice(2));
  }
  let port;
  try {
    const doc = JSON.parse(fs.readFileSync(path.join(dir, "settings.json"), "utf8").replace(/^\uFEFF/, ""));
    const env = doc?.env;
    const settings = env && typeof env === "object" && !Array.isArray(env)
      && Object.keys(env).some(key => key.startsWith("CLAUDE_MEM_")) ? env : doc;
    port = settings?.CLAUDE_MEM_WORKER_PORT;
  } catch {}
  // Keep the default in step with src/shared/install-port.ts.
  if (!port) {
    const uid = process.getuid?.();
    const folder = windows ? path.win32.resolve(dir).toLowerCase() : path.resolve(dir);
    const offset = uid === undefined
      ? require("node:crypto").createHash("sha256").update(folder, "utf8").digest().readUInt32BE(0) % 100
      : ((uid % 100) + 100) % 100;
    port = 37700 + offset;
  }
  process.stdout.write(String(port));
' 2>/dev/null)}"
```

## Workflow

### Step 1: Determine the Project Name

Same worktree-detection pattern as `timeline-report`. In a worktree, the data source is the **parent project**:

```bash
# Compare at the repository root: from a subdirectory git prints one path absolute and the other relative.
repo_root=$(git rev-parse --show-toplevel 2>/dev/null)
repo_root=${repo_root:-$PWD}
git_dir=$(git -C "$repo_root" rev-parse --git-dir 2>/dev/null)
git_common_dir=$(git -C "$repo_root" rev-parse --git-common-dir 2>/dev/null)
if [ "$git_dir" != "$git_common_dir" ]; then
  parent_project=$(basename "$(dirname "$git_common_dir")")
else
  parent_project=$(basename "$repo_root")
fi
echo "$parent_project"
```

### Step 2: Fetch the Full Timeline and Save It

```bash
(
  mkdir -p .scratch || exit 1
  timeline_tmp=$(mktemp .scratch/cm-timeline.md.XXXXXX) || exit 1
  trap 'rm -f "$timeline_tmp"' EXIT

  if ! http_status=$(curl -sS --no-location -o "$timeline_tmp" -w '%{http_code}' \
    "http://localhost:${WORKER_PORT}/api/context/inject?project=PROJECT_NAME&full=true"); then
    echo "Timeline fetch failed." >&2
    exit 1
  fi
  if [[ "$http_status" != 2[0-9][0-9] ]]; then
    echo "Timeline fetch failed (HTTP $http_status)." >&2
    exit 1
  fi
  if [ ! -s "$timeline_tmp" ]; then
    echo "Timeline fetch returned an empty body." >&2
    exit 1
  fi
  if [ -d .scratch/cm-timeline.md ]; then
    echo "Cannot save the timeline because .scratch/cm-timeline.md is a directory." >&2
    exit 1
  fi
  mv -f "$timeline_tmp" .scratch/cm-timeline.md && wc -l .scratch/cm-timeline.md
)
```

If the fetch fails, report the error and stop. Proceed to Step 3 only with a timeline saved by this run. Confirm it has the expected structure (preamble, then date headers like `### Mon DD, YYYY`, then numeric observation lines `<id> <time> <emoji> <title>` and session boundary lines `S<n> <prompt> (Mon DD at HH:MMpm)`).

### Step 3: Split the Timeline Into Per-ISO-Week Files

Write a Python script to `.scratch/split-timeline.py` that:

1. Parses date headers (`### Mon DD, YYYY`).
2. Groups days into ISO weeks via `date.isocalendar()` (Monday-start).
3. Emits one file per week to `docs/timeline-weeks/<YYYY>-W<NN>-<MonDD>-to-<MonDD>.md`, preserving each day's section verbatim.
4. Runs a dual-pass sanity check: total observations distributed must equal the count in the source file.

Output structure (filenames illustrative):

```
docs/timeline-weeks/
  README.md                       # weekly index table
  YYYY-W<NN>-MonDD-to-MonDD.md    # one per ISO week the timeline covers
  ...
```

Each weekly file should preserve the original daily sections verbatim. Do not paraphrase at this stage — the digest agents need raw fidelity.

**Count the resulting files** before launching the pipeline. That count is `TOTAL` and drives every subsequent step. Empty weeks (zero observations between active weeks) should be skipped — the pipeline only operates on weeks that have content.

### Step 4: Build the Weekly Index README

Write `docs/timeline-weeks/README.md` with a markdown table: Week | Dates | Observations | Sessions | File. This becomes the operator's roadmap and helps the agents understand pacing (peak weeks vs trough weeks).

### Step 5: Run the Consecutive Subagent Pipeline

**Critical: subagents run sequentially, NOT in parallel.** Each agent receives the prior agent's carry-forward block. This is the entire point of the skill — without it you have N disjoint summaries; with it you have an N-chapter serial narrative.

Create the output directory:

```bash
mkdir -p docs/timeline-weeks/digests
```

For each week, in chronological order, dispatch a Task subagent (general-purpose) with this prompt template. **Wait for each agent to complete before launching the next.** Capture the carry-forward block from the result and inject it as `STORY_SO_FAR` into the next prompt.

#### Subagent Prompt Template

```
You are writing chapter {N} of {TOTAL} in a serial week-by-week digest of the {PROJECT} project's development history. Chapters 1 through {N-1} are written. {SPECIAL_NOTE: e.g. "This is the LARGEST week", "This is the TROUGH", "This is the FINAL chapter", "This is the ONLY chapter — both first AND final week"}.

> Continued in references/overflow.md
