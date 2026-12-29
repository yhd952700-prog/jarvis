# World Monitor audit (2026-12-29)

Queue 94. koala73/worldmonitor, 96,442 stars (2026-12-29
17:39 UTC fetch), 56 releases, realtime global-intelligence
dashboard: news aggregation, geopolitics/conflict/maritime/
aviation/market/cyber/climate layers, dual map engines,
cross-stream correlation, CII country-instability index,
local AI (Ollama), Tauri desktop, terminal dashboard,
CLI/SDK/MCP. First line execution-risk stopped after
claim/worktree; this takeover landed the judgement.

Licence AGPL-3.0-only (GitHub detector + README License
section double-checked): restricted, learn design only,
no code taken; commercial licence not touched; trademark
not used. Nothing installed/run/cloned, no real account
touched. Trade is one job Jarvis does, not singled out
as core.

## Three piles
- Already stronger: approval gate / outbound always asks,
  Space isolation, no default model, spend caps, telemetry
  default off, localhost binding, locked console shape, no
  owner login wall, memory provenance.
- Missing and worth learning (landed): situation-brief
  admission judgement sole authority in
  src/common/situation_value.py --
  judged_situation_brief/brief_may_claim_escalation. Every
  signal needs source attribution and a freshness judgement;
  stale publishes labelled stale, never as realtime;
  escalation/deescalation claims need at least two
  independent signal streams corroborating, a single source
  never claims escalation; an AI-generated brief must be
  labelled generated and carry its source list; garbage
  reads None and never publishes.
- Not learning: whole dashboard as second console
  authority (shape Hughes-locked), AGPL code, hosted Pro /
  commercial-licence surface, 500+ data sources default
  outbound, curl|bash one-line install.

## Registered triggers
Layer-catalogue admission judgement, alert-rule outbound
judgement (Slack/mail/webhook always through approval),
MCP call quota judgement, country risk-band judgement --
pending real intelligence wiring.

## Verification
Guard tests/test_world_monitor_audit_20261229.py red
ModuleNotFoundError then green 5 passed; narrow regression
world-monitor+chainlit 9 passed (--noconftest labelled,
terminal state by CI); ruff F,E9 clean. Unverified:
licence LICENSE original text verbatim (detector+README
double-check), their runtime, CI terminal, full conftest,
real intelligence wiring, Windows real machine, Hughes
visual check.
