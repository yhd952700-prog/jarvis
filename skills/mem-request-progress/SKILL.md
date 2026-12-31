---
name: mem-request-progress
description: "Group recent conversations into overall requests, review each one's progress from memory, sort each into one of the owner's focus areas and group each area's requests into sub focuses, and write the b"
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
  upstream_path: plugin/skills/request-progress/SKILL.md
  extraction: 'SKILL.md only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

> **Jarvis gate:** Jarvis memory data face only; hooks/scripts/telemetry not extracted, no external upload, privacy scope respected; destructive/account/external actions Hughes-approved.

# Request Progress

My Work shows one card per **human request**, built from the human's own prompts: a conversation's first substantive ask owns its follow-ups, and agent work, activity and progress sit beneath it, even before any work is recorded. People rarely finish a goal in one conversation, though. They `/clear`, switch worktrees, hand off to Codex, come back the next day. This skill checks each new conversation's opening ask against the open requests in its project to join those conversations into one **overall request**, then reviews each request from memory, names it, and writes the build story.

`${CLAUDE_SKILL_DIR}` is the folder holding this file. Every step runs one CLI:

```bash
CLI="bun ${CLAUDE_SKILL_DIR}/scripts/request-groups.mjs"
```

It reads `claude-mem.db` and saves the ledger in `work-view/` under the worker's data directory. An environment setting for `CLAUDE_MEM_DATA_DIR` takes precedence over the value in `~/.claude-mem/settings.json`. With neither set, the directory is `~/.claude-mem`. The `record-focus` and `record-sub-focus` commands save through the running claude-mem worker because focus areas and sub focuses sync between computers. My Work picks up changes within a second: grouped conversations show as one card that starts at the earliest ask, with a progress meter; the request page shows the build story, how released work landed (usage, value, regressions, why each change was made) and its work product; each card shows the focus area it sits in; the build story's first paragraph is My Work's recap, and the story sheet shows shipping velocity, the narrative and preferences. A review never changes a request's recorded status.

**Language.** Write every value My Work shows (request titles, review summaries, narratives, milestones and outcome texts, focus-area names, goals and abouts, sub focus names, the build story and preferences) in the human language most of the owner's asks are written in, ignoring code, file paths, URLs, repository and product names. Decide that language once, from the asks across this run's requests, and give it to every subagent. The automatic refresh, which asks for one section at a time, names it in each question: `CLAUDE_MEM_WORK_VIEW_TEXT_LANGUAGE` when it is set, otherwise the language its grouping step found in the asks, kept for later runs, and with none found yet the computer's own language. The grouping question itself names only the setting, so a language decided earlier never steers the answer that decides it again. A step that runs on its own and is not told the language decides it from all of the owner's words its input holds, previous reviews' quotes included, not from the latest asks alone. Quotes stay verbatim, in the language they were typed in. A review or the story's narrative written earlier in another language is rewritten in the owner's language the next time it is updated. Two things keep their wording: the title of an open request a conversation continues, and every preference statement carried over from the previous story, because My Rules ties the owner's decisions to that exact text. New titles and new statements follow the owner's language.

Default window: 14 days. Use the window the user asks for.

## 1. Group conversations into overall requests

A human request is the top level of My Work: every conversation's opening ask either starts a request or continues one. Grouping decides **once per conversation**, from its opening substantive ask, and decisions already in the ledger are kept. Requests stay inside one project root (the project key before its first `/`, so worktrees of one repo share requests): `apply` refuses a group whose conversations come from different roots unless the decision names the request's `projectRoot`, in which case every conversation it lists joins that request and the request records that root.

Before any batch reaches you, the worker's judge files each new conversation on its own (`$CLI judge --days 14` shows what it would do; `--apply` writes it). A code link (the conversation wrote to the same work-state list, or recorded the same `request_id`, as one open request) joins at once. On a CMEM Pro or OpenRouter install, Jev then checks the opening ask against the root's open requests: a check score of 0.8 or more joins the request (a `judge` link whose evidence names the judge and its score, and the request records its root), 0.5 to 0.8 makes the conversation its own request with a suggestion the owner accepts or declines on its card in My Work ("Looks like part of …"), and below 0.5 it starts its own request. A request the judge starts is titled with its opening ask's first sentence, copied, until section 3 names it. Only conversations the judge could not place (no code link and no Jev, or a refused or failed call) come to `grouping-input`.

```bash
$CLI grouping-input --days 14
```

It returns one batch: up to 20 conversations the ledger has not decided yet, earliest first, all from one project `root`, each with its `openingAsk` and work lists; that root's `openRequests` (title, `anchor` conversation, `anchorAsk`, `recentAsks`; shipped and abandoned requests are left out); and `proposedLinks`, conversations code already linked because they wrote to the same work-state list or recorded the same `request_id` (keep these unless the list is obviously a generic bucket). `remaining` counts the undecided conversations left for later batches. Apply each batch, then run `grouping-input` again until `conversations` is empty.

Decide every conversation in the batch:

- **continue**: it serves one of the `openRequests` (or another conversation in the same batch).
- **new**: it starts its own overall request (a group of one).
- **ignore**: it is not a human goal (an automated naming prompt, a bot kickoff, a pasted transcript with no ask).

Evidence for **continue**, strongest first:

1. The ask refers back to earlier work: "this is excellent work, can you now …", "continue the X", a PR or branch name, a pasted handoff.
2. The same named artifact (feature, page, skill, release, bug) appears in both asks within a few days.
3. Memory confirms it: `mem_search` for the artifact finds observations from both conversations describing the same change.

Similar wording alone is not evidence, and neither is sharing a repo. When unsure, make it **new**: a wrongly merged card hides work, a split card only shows up twice. To continue an open request, list its `anchor` first, then the new conversations, keep its title, and add a link with the evidence. List only conversations from the batch (and an open request's anchor first).

Apply the decisions:
