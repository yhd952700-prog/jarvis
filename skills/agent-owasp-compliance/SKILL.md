---
name: agent-owasp-compliance
description: "Check any AI agent codebase against the OWASP Agentic Security Initiative (ASI) Top 10 risks. Use this skill when: - Evaluating an agent system's security posture before production deployment - Runnin"
version: 1.0.0
author: GitHub, Inc.
license: MIT
source_tier: third_party
category: security
capabilities: []
allowed-tools: []
metadata:
  upstream_repo: "github/awesome-copilot"
  upstream_commit: 1ce755abcc76d8139848ccb1b6a5f4674e8b09bc
  upstream_path: skills/agent-owasp-compliance/SKILL.md
  extraction: 'SKILL.md + references/*.md only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

> **Jarvis gate:** Draft/review only; external sends, publishing, spend and account/cloud changes Hughes-approved, keys via vault never printed, no invented data.

# Agent OWASP ASI Compliance Check

Evaluate AI agent systems against the OWASP Top 10 for Agentic Applications 2026, published in December 2025 by the OWASP GenAI Security Project's Agentic Security Initiative (ASI).

## Overview

The OWASP Top 10 for Agentic Applications defines the highest-impact security risks specific to autonomous AI agents — not LLMs, not chatbots, but agents that call tools, access systems, and act on behalf of users. This skill checks whether your agent implementation has controls for each risk. The IDs and names below are the published ones; use them as written in reports so each finding traces back to the OWASP entry.

```
Codebase → Scan for controls against each ASI risk:
  ASI01: Agent Goal Hijack
  ASI02: Tool Misuse and Exploitation
  ASI03: Identity and Privilege Abuse
  ASI04: Agentic Supply Chain Vulnerabilities
  ASI05: Unexpected Code Execution (RCE)
  ASI06: Memory & Context Poisoning
  ASI07: Insecure Inter-Agent Communication
  ASI08: Cascading Failures
  ASI09: Human-Agent Trust Exploitation
  ASI10: Rogue Agents
→ Generate Compliance Report (X/10 covered)
```

## The 10 Risks

| Risk | Name | What to Look For |
|------|------|-----------------|
| ASI01 | Agent Goal Hijack | Untrusted input (prompts, documents, retrieved content, tool output) validated before it can change goals, plans or tool calls |
| ASI02 | Tool Misuse and Exploitation | Tool allowlists, per-tool least privilege, argument validation, rate and cost limits |
| ASI03 | Identity and Privilege Abuse | Per-agent identity, short-lived scoped credentials, no self-promotion, no unscoped privilege inheritance on delegation |
| ASI04 | Agentic Supply Chain Vulnerabilities | Signed or hash-pinned plugins, tools, prompts and MCP servers, dependency pinning, SBOM |
| ASI05 | Unexpected Code Execution (RCE) | No `eval()`/`exec()` or `shell=True` on agent-generated input outside an isolated sandbox (separate process, non-root, no network by default, limited filesystem and resources) |
| ASI06 | Memory & Context Poisoning | Validated memory and RAG writes, per-user or per-tenant segmentation, provenance, expiry of unverified entries |
| ASI07 | Insecure Inter-Agent Communication | Authenticated and signed inter-agent messages, replay protection, no blind trust of peer agents |
| ASI08 | Cascading Failures | Circuit breakers and quotas between agents, deterministic policy enforcement outside the planner, fail-closed |
| ASI09 | Human-Agent Trust Exploitation | Explicit confirmation for sensitive actions, risk summaries not written by the model, previews with no side effects |
| ASI10 | Rogue Agents | Tamper-evident audit trail, behavioral monitoring against a baseline, kill switch and credential revocation |

---

## Check ASI01: Agent Goal Hijack

Look for input validation that runs **before** tool execution, not after LLM generation. OWASP treats all natural-language input, including uploaded documents and retrieved content, as untrusted until it has been validated.

```python
from pathlib import Path

def check_asi_01(project_path: str) -> dict:
    """ASI01: Is user input validated before reaching tool execution?"""
    positive_patterns = [
        "input_validation", "validate_input", "sanitize",
        "classify_intent", "prompt_injection", "threat_detect",
        "PolicyEvaluator", "PolicyEngine", "check_content",
    ]
    # eval/exec/shell=True patterns belong to ASI05 (Unexpected Code Execution)

    # Scan Python files for signals
    root = Path(project_path)
    positive_matches = []

    for py_file in root.rglob("*.py"):
        content = py_file.read_text(errors="ignore")
        for pattern in positive_patterns:
            if pattern in content:
                positive_matches.append(f"{py_file.name}: {pattern}")

    positive_found = len(positive_matches) > 0

    return {
        "risk": "ASI01",
        "name": "Agent Goal Hijack",
        "status": "pass" if positive_found else "fail",
        "controls_found": positive_matches,
        "recommendation": "Add input validation before tool execution, not just output filtering"
    }
```

**What passing looks like:**
```python
# GOOD: Validate before tool execution
result = policy_engine.evaluate(user_input)
if result.action == "deny":
    return "Request blocked by policy"
tool_result = await execute_tool(validated_input)
```

**What failing looks like:**
```python
# BAD: User input goes directly to tool
tool_result = await execute_tool(user_input)  # No validation
```

---

## Check ASI02: Tool Misuse and Exploitation

Verify tools have allowlists, argument validation, and bounded scope, so a legitimate tool cannot be used in an unsafe or unintended way.

**What to search for:**
- Tool registration with explicit allowlists (not open-ended)
- Argument validation before tool execution
- Per-tool least privilege: read-only where possible, no send or delete rights a tool does not need
- Rate, cost or token budgets on tool calls

**Failing:** Agent has access to all tools by default.
**Passing:** Agent capabilities defined as a fixed allowlist, unknown tools denied.

**Passing example:**
```python
ALLOWED_TOOLS = {"search", "read_file", "create_ticket"}

def execute_tool(name: str, args: dict):
    if name not in ALLOWED_TOOLS:
        raise PermissionError(f"Tool '{name}' not in allowlist")
    # validate args...
    return tools[name](**validated_args)
```

---

## Check ASI03: Identity and Privilege Abuse

Verify each agent has its own identity and cannot gain privileges it was not granted, directly or through delegation.

**What to search for:**
- Per-agent credentials, not shared credentials or string names (`agent_name = "my-agent"`)
- Cryptographic identity (DID-based `did:web:` / `did:key:`, Ed25519 or similar signing) bound to specific capabilities
- Short-lived, task-scoped credentials with rotation
- Privilege level checks before sensitive operations
- No self-promotion patterns (agent changing its own trust score or role)
- Delegation narrowing (child scope <= parent scope)
- Escalation requires external attestation (human or SRE witness)

**Failing:** Agent can modify its own configuration or permissions, or all agents share one credential.
**Passing:** Each agent holds its own scoped credential, and privilege changes require out-of-band approval (e.g., Ring 0 requires SRE attestation).

---

## Check ASI04: Agentic Supply Chain Vulnerabilities

Verify agent plugins, tools, prompts and MCP servers have integrity verification.

**What to search for:**
- `INTEGRITY.json` or manifest files with SHA-256 hashes
- Signature verification on plugin installation
- Dependency pinning (no `@latest`, `>=` without upper bound)
- Prompts and tool definitions pinned by content hash or commit, not fetched unpinned at runtime
- SBOM generation

---

## Check ASI05: Unexpected Code Execution (RCE)

Verify that agent-generated code or model-influenced input cannot reach an interpreter or shell unchecked.

**What to search for:**
- No `eval()` or `exec()` on agent-generated code or content in the agent's own process, or anywhere that does not meet the isolation properties below
- No `subprocess.run(shell=True)` or `os.system()` with model- or user-controlled input
- Human approval or an allowlist for auto-executed commands

**Isolation properties (all required for execution to count as sandboxed):**
- A process boundary separate from the agent: container, microVM or separate OS process. Restricted globals passed to `exec` inside the agent's interpreter do not count.
- Runs as non-root, with no added capabilities
- No network by default; any egress goes through an explicit allowlist
- Filesystem limited to a scratch or read-only workspace, with no host mounts and no access to the agent's credentials or environment secrets
- CPU, memory and wall-clock limits, with the sandbox discarded after each run

**Failing:** `exec()` called on model output inside the agent loop, including with restricted

> Continued in references/overflow.md.
