"""Pi coding-agent harness status single exit (逐面换开源 Pi 面).

选一: Pi (earendil-works/pi, MIT whole monorepo: pi-ai unified
LLM API + pi-agent-core agent loop + pi-coding-agent CLI +
pi-tui, npm @earendil-works/pi-coding-agent pinned 1.11.0,
Node >=22.19) as the coding-harness winner; cline / aider /
gemini-cli stay duplicate losers per the 补扫 ledger (design
only, never a second harness authority). Whole official usage
= npm install -g --ignore-scripts
@earendil-works/pi-coding-agent, then pi interactive / --print
/ --mode json / --mode rpc (JSONL) / SDK, proven by
scripts/pi_harness_poc.py on the pi-verify Actions runner
(heavy: ~171MB node_modules, never on this 1.5-core host).

Boundary (honest, no fake green): shipped agent authority stays
Jarvis orchestration/agent_runtime with Space isolation and
approval gates; Pi deliberately ships no permission popups and
its bash/edit/write tools would bypass Jarvis approval if wired
raw. Pi is a second agent-loop authority; wiring it (RPC behind
approval + Space sandbox) needs an authority ruling first.
This exit only reports status; zero self-built lines deleted.
Model prompt/tool execution NOT_VERIFIED (no live key in POC).
"""
from __future__ import annotations

from typing import Any

from src.common.policy_value import path_tool_status

__all__ = ["pi_harness_status"]


def pi_harness_status() -> dict[str, Any]:
    # PATH probe only; the tool itself is never executed.
    return path_tool_status(
        'Pi', 'MIT', ('pi',),
        'runs_pi',
        'status only; MIT whole official set 1.11.0 '
        '(@earendil-works/pi-coding-agent, Node >=22.19) '
        'coding-harness winner over cline/aider/gemini-cli '
        '(duplicate losers, design only); heavy npm set, '
        'Actions POC only, Jarvis orchestration stays shipped '
        'agent authority, Hughes ruling 2027-01-01 approval+Space first, entry pi-check, ruling done before '
        'wiring, zero self-built deleted, model prompt '
        'NOT_VERIFIED',
        pinned_version='1.11.0')
