"""Automation surface shape judgement sole authority
(automation-check 20261226).

Contracts/sessions were already judged (action/session-check);
the remaining automation faces were not: a TS verdict or space
checker returning "false" was bool()-read as an open gate, a
hotkey registrar returning "false" fake-registered, confirmation
tickets issued for bool/float steps and repr session identities,
garbage consume crashed instead of refusing, and garbage audit
rows crashed replay.  Write faces refuse; read faces clean.
Label/step/flag judgement delegates to ``action_value``.

automation-check-b: decision consumption (gate/guard verdict
objects), tool arguments, ticket tokens and result detail were
still bool()/str()-read -- allowed="false" registered tools and
executed actions, falsy garbage session ids closed every
session, and container reasons/details repr-rode secrets.

automation-check-c: gateway consumption (status/estop/shell
decision/outcome/approved-execute) trusted tampered attrs and
dict shapes -- allowed="false" deferred/executed, container
stdout repr-rode, future decided_at + foreign space + overlong
approved command executed.  Judged here, consumed fail-closed.
"""
from __future__ import annotations

import re
from typing import Any, Dict, Optional, Tuple

from .action_value import (
    MAX_REF, action_label_or_none, clean_summary, clean_text,
    finite_time_or_none, flag_or_false, step_or_none, text_or_none,
)
from .policy_value import strict_int
from .redaction import redact_secrets, redact_text

__all__ = [
    "clean_count_or_zero", "clean_detail", "clean_hotkeys",
    "fingerprint_or_none",
    "judged_shell_outcome",
    "clean_label", "clean_params", "clean_replay_text",
    "clean_timestamp", "decision_open", "flag_or_false",
    "identity_or_none", "kind_or_unknown", "preview_or_none",
    "step_or_none", "verdict_flag",
    "judged_execution_mode", "mode_may_execute",
    "judged_egress_consent",
]


def identity_or_none(value: Any) -> Optional[str]:
    """Non-empty bounded single-line identity or None."""
    label = action_label_or_none(value, MAX_REF)
    return label or None


def fingerprint_or_none(value: Any) -> Optional[str]:
    """Action fingerprint: exact sha256 hex, else identity label.

    A real fingerprint is 64 lowercase hex chars; the label
    secret-shape gate intermittently refuses such digests as
    high-entropy secrets, which made confirmation issuance fail
    with fingerprint_missing for legitimate plans.  The exact
    digest shape is the canonical form and passes as itself;
    short test labels (fp-1) keep the identity judgement.
    """
    if type(value) is str and len(value) == 64 and all(
            ch in "0123456789abcdef" for ch in value):
        return value
    return identity_or_none(value)


def preview_or_none(value: Any, high: int = 200) -> Optional[str]:
    if type(high) is not int:
        return None
    if type(value) is not str:
        return None
    text = text_or_none(value, 2000)
    return None if text is None else text[:high]


def kind_or_unknown(value: Any) -> str:
    if type(value) is not str:
        return "unknown"
    return value.strip().lower() or "unknown"


def decision_open(decision: Any, fields: Tuple[str, ...]) -> bool:
    """A verdict object opens only when every named field is the
    true boolean True; garbage objects/properties read closed,
    never bool()-read and never crash the caller."""
    try:
        return all(getattr(decision, field, None) is True
                   for field in fields)
    except Exception:  # noqa: BLE001 - evil property reads closed
        return False


def clean_detail(value: Any) -> Dict[str, Any]:
    """Result/guard detail: judged JSON copy, secret-named values
    masked, garbage reads empty -- never a live alias or repr."""
    return redact_secrets(clean_summary(value))


def verdict_flag(value: Any) -> bool:
    """Gate/checker verdicts: only true True opens."""
    return flag_or_false(value)


def clean_hotkeys(value: Any) -> Tuple[Tuple[str, ...], ...]:
    """Hotkey combos: a bare string is not a combo list, garbage
    keys drop the combo, never repr a key into a registration."""
    if type(value) not in (list, tuple):
        return ()
    combos = []
    for combo in value[:16]:
        if type(combo) not in (list, tuple) \
                or not 1 <= len(combo) <= 6:
            continue
        keys = [action_label_or_none(key, 32) for key in combo]
        if all(keys):
            combos.append(tuple(key.lower() for key in keys if key))
    return tuple(combos)


def clean_label(value: Any, high: int = MAX_REF) -> str:
    if type(high) is not int:
        return ""
    if type(value) is not str:
        return ""
    return redact_text(clean_text(value, high))


def clean_replay_text(value: Any) -> str:
    return clean_label(value, MAX_REF)


def clean_params(value: Any) -> Dict[str, Any]:
    return redact_secrets(clean_summary(value))


def clean_timestamp(value: Any) -> float:
    number = finite_time_or_none(value)
    return number if number is not None and number >= 0 else 0.0


def clean_count_or_zero(value: Any) -> int:
    number = strict_int(value)
    return number if number is not None and number >= 0 else 0


def judged_shell_outcome(outcome: Any) -> Dict[str, Any]:
    """Reliable-operation outcome re-judged for the shell face:
    only an exact dict with ok true True and an exact-dict result
    yields output; stdout/stderr exact text (secret-redacted,
    bounded), returncode exact int else None.  Garbage is an
    honest empty failure, never a crash or a container repr."""
    failed = {"stdout": "", "stderr": "", "returncode": None}
    if type(outcome) is not dict:
        return failed
    if outcome.get("ok") is not True:
        message = outcome.get("message") or outcome.get("error")
        return {**failed, "stderr": clean_label(message, 4000)}
    result = outcome.get("result")
    if type(result) is not dict:
        return failed
    code = strict_int(result.get("returncode"))
    return {
        "stdout": clean_label(result.get("stdout"), 4000),
        "stderr": clean_label(result.get("stderr"), 4000),
        "returncode": code if code is not None
        and -2**31 <= code <= 2**31 - 1 else None,
    }


_EXECUTION_MODES = frozenset(
    {"act", "background", "dry_run", "guide"})


def judged_execution_mode(value: Any) -> Optional[str]:
    """Desktop execution mode, exact spelling only.

    thinkflowlab-audit 20261229: Act/Background execute,
    Dry run previews and Guide only shows steps.  A garbage or
    variant spelling must never default to act -- unknown reads
    None and the caller refuses (fail-closed).
    """
    if type(value) is not str:
        return None
    return value if value in _EXECUTION_MODES else None


def mode_may_execute(value: Any) -> bool:
    """Only judged act/background may open an executing session."""
    return judged_execution_mode(value) in ("act", "background")


_RECIPIENT_RE = re.compile(r"[a-z0-9][a-z0-9._-]{0,63}")


def _recipient_set(value: Any) -> Optional[frozenset]:
    if type(value) is not list or len(value) > 64:
        return None
    out = set()
    for item in value:
        if type(item) is not str or not _RECIPIENT_RE.fullmatch(item):
            return None
        out.add(item)
    return frozenset(out)


def judged_egress_consent(accepted: Any, current: Any) -> str:
    """Consent before the first frame, named recipients only.

    freefall-audit 20261229 (MIT, walidboulanouar/freefall):
    consent names every hosted service that receives screen or
    voice; a run naming a service not yet accepted asks again.
    Only an exact recipient set fully covered by the accepted
    set may send; a new recipient or any garbage shape reads
    "ask" -- never permission to send (fail-closed).
    """
    accepted_set = _recipient_set(accepted)
    current_set = _recipient_set(current)
    if accepted_set is None or current_set is None:
        return "ask"
    return "send" if current_set <= accepted_set else "ask"


_NODE_RE = re.compile(r"[a-z0-9][a-z0-9._-]{0,63}")
_MAX_EVENT_HOPS = 16


def judged_event_propagation(event_space: Any, target_space: Any,
                             hop_count: Any, visited: Any,
                             target_node: Any) -> Optional[str]:
    """Event-graph propagation, loop- and Space-safe.

    huginn-audit 20261229 (MIT, huginn/huginn): agents create and
    consume events propagating along a directed graph.  In Jarvis
    that graph must never cross a Space boundary, revisit a node
    (loop), or run past a bounded hop count; garbage shapes read
    None and never propagate (fail-closed).
    """
    for space in (event_space, target_space):
        if type(space) is not str or not _NODE_RE.fullmatch(space):
            return None
    if type(hop_count) is not int or hop_count < 0:
        return None
    if type(visited) is not list or len(visited) > 256:
        return None
    for node in visited:
        if type(node) is not str or not _NODE_RE.fullmatch(node):
            return None
    if type(target_node) is not str or not _NODE_RE.fullmatch(target_node):
        return None
    if event_space != target_space:
        return "refuse_cross_space"
    if target_node in visited:
        return "refuse_loop"
    if hop_count >= _MAX_EVENT_HOPS:
        return "refuse_hop_limit"
    return "propagate"


def event_may_propagate(event_space: Any, target_space: Any,
                        hop_count: Any, visited: Any,
                        target_node: Any) -> bool:
    """Only a judged propagate verdict may deliver the event."""
    return judged_event_propagation(
        event_space, target_space, hop_count, visited,
        target_node) == "propagate"


_HOME_ACTION_KINDS = frozenset({
    "light", "switch", "climate", "media", "cover", "fan",
    "lock", "alarm", "heating", "garage_door",
})
_HOME_DANGEROUS_KINDS = frozenset({
    "lock", "alarm", "heating", "garage_door",
})


def judged_home_automation(integration: Any,
                           registered_integrations: Any,
                           space: Any, device_space: Any,
                           owner_bound: Any, control_path: Any,
                           owner_approved_cloud: Any,
                           action_kind: Any,
                           approval_granted: Any,
                           debounce_seconds: Any,
                           max_triggers_per_hour: Any,
                           credentials_leave_device: Any,
                           remote_access_exposed: Any,
                           owner_approved_remote: Any) -> Optional[str]:
    """Home-automation admission, local-first and owner-bound.

    home-assistant-audit 20261229 (Apache-2.0,
    home-assistant/core): local control and privacy first,
    devices connect through named integrations, automations
    run trigger/condition/action.  In Jarvis an automation
    may run only with a registered integration, a device in
    the same Space bound to the owner, local control (cloud
    needs owner approval), approval for dangerous actions
    (locks, alarms, heating, garage doors), bounded trigger
    debounce/rate, credentials never leaving the device, and
    no unapproved remote exposure; garbage reads None and
    never runs (fail-closed).
    """
    if type(integration) is not str or not _NODE_RE.fullmatch(integration):
        return None
    if type(registered_integrations) not in (list, tuple):
        return None
    if not 1 <= len(registered_integrations) <= 256:
        return None
    for name in registered_integrations:
        if type(name) is not str or not _NODE_RE.fullmatch(name):
            return None
    if len(set(registered_integrations)) != len(registered_integrations):
        return None
    for value in (space, device_space):
        if type(value) is not str or not _NODE_RE.fullmatch(value):
            return None
    for flag in (owner_bound, owner_approved_cloud, approval_granted,
                 credentials_leave_device, remote_access_exposed,
                 owner_approved_remote):
        if type(flag) is not bool:
            return None
    if type(control_path) is not str or type(action_kind) is not str:
        return None
    if type(debounce_seconds) is not int:
        return None
    if type(max_triggers_per_hour) is not int:
        return None
    if integration not in registered_integrations:
        return "refuse_unregistered_integration"
    if device_space != space:
        return "refuse_cross_space_device"
    if not owner_bound:
        return "refuse_device_not_owner_bound"
    if control_path not in ("local", "cloud"):
        return "refuse_unknown_control_path"
    if control_path == "cloud" and not owner_approved_cloud:
        return "refuse_cloud_without_owner_approval"
    if action_kind not in _HOME_ACTION_KINDS:
        return "refuse_unknown_action_kind"
    if action_kind in _HOME_DANGEROUS_KINDS and not approval_granted:
        return "refuse_dangerous_action_needs_approval"
    if not 0 <= debounce_seconds <= 3600:
        return "refuse_trigger_bounds"
    if not 1 <= max_triggers_per_hour <= 120:
        return "refuse_trigger_bounds"
    if credentials_leave_device:
        return "refuse_credentials_leave_device"
    if remote_access_exposed and not owner_approved_remote:
        return "refuse_remote_without_owner_approval"
    return "run"


def home_automation_may_run(**kwargs: Any) -> bool:
    """Only a judged run verdict may execute the automation."""
    return judged_home_automation(**kwargs) == "run"


_DEPLOY_MODES = frozenset({"full", "modified_flows", "modified_nodes"})
_MAX_FLOW_NODES = 500
_MAX_FLOW_MESSAGE_BYTES = 1048576
_MAX_FLOW_RATE_PER_MINUTE = 600


def _flow_name_set(value: Any, cap: int) -> Optional[frozenset]:
    if type(value) not in (list, tuple) or not 1 <= len(value) <= cap:
        return None
    out = set()
    for item in value:
        if type(item) is not str or not _NODE_RE.fullmatch(item):
            return None
        out.add(item)
    if len(out) != len(value):
        return None
    return frozenset(out)


def judged_flow_deployment(space_id: Any, context_space: Any,
                           deploy_mode: Any, node_ids: Any,
                           node_types: Any,
                           registered_node_types: Any, wires: Any,
                           credentials_in_flow: Any,
                           dangerous_present: Any, approved: Any,
                           message_limit_bytes: Any,
                           rate_limit_per_minute: Any) -> Optional[str]:
    """Flow deployment admission, registered nodes only.

    node-red-audit 20261229 (Apache-2.0, node-red/node-red):
    flows wire registered node types and deploy full or
    modified-only, with credentials kept out of the flow file.
    In Jarvis only registered node types deploy, wires must
    land on real nodes with no cycle, context stays in its
    Space, credentials never ride in flow JSON, dangerous
    nodes need approval, and message size/rate stay bounded;
    garbage shapes read None and never deploy (fail-closed).
    """
    for space in (space_id, context_space):
        if type(space) is not str or not _NODE_RE.fullmatch(space):
            return None
    if type(deploy_mode) is not str:
        return None
    ids = _flow_name_set(node_ids, _MAX_FLOW_NODES)
    registered = _flow_name_set(registered_node_types, 512)
    if ids is None or registered is None:
        return None
    if type(node_types) not in (list, tuple) \
            or len(node_types) != len(node_ids):
        return None
    for node_type in node_types:
        if type(node_type) is not str:
            return None
    if type(wires) not in (list, tuple) or len(wires) > 4096:
        return None
    edges = []
    for wire in wires:
        if type(wire) not in (list, tuple) or len(wire) != 2:
            return None
        src, dst = wire
        if type(src) is not str or type(dst) is not str:
            return None
        edges.append((src, dst))
    for flag in (credentials_in_flow, dangerous_present, approved):
        if type(flag) is not bool:
            return None
    for limit in (message_limit_bytes, rate_limit_per_minute):
        if type(limit) is not int:
            return None
    if deploy_mode not in _DEPLOY_MODES:
        return "refuse_unknown_deploy_mode"
    if context_space != space_id:
        return "refuse_context_cross_space"
    if any(t not in registered for t in node_types):
        return "refuse_unregistered_node"
    if any(src not in ids or dst not in ids for src, dst in edges):
        return "refuse_dangling_wire"
    graph = {node: [] for node in ids}
    for src, dst in edges:
        graph[src].append(dst)
    state = {}

    def visit(node: str) -> bool:
        state[node] = 1
        for nxt in graph[node]:
            if state.get(nxt) == 1:
                return True
            if state.get(nxt) is None and visit(nxt):
                return True
        state[node] = 2
        return False

    if any(state.get(n) is None and visit(n) for n in ids):
        return "refuse_cycle"
    if credentials_in_flow:
        return "refuse_credentials_in_flow"
    if dangerous_present and not approved:
        return "refuse_dangerous_needs_approval"
    if not 1 <= message_limit_bytes <= _MAX_FLOW_MESSAGE_BYTES:
        return "refuse_message_unbounded"
    if not 1 <= rate_limit_per_minute <= _MAX_FLOW_RATE_PER_MINUTE:
        return "refuse_rate_unbounded"
    return "deploy"


def flow_may_deploy(space_id: Any, context_space: Any,
                    deploy_mode: Any, node_ids: Any,
                    node_types: Any, registered_node_types: Any,
                    wires: Any, credentials_in_flow: Any,
                    dangerous_present: Any, approved: Any,
                    message_limit_bytes: Any,
                    rate_limit_per_minute: Any) -> bool:
    """Only a judged deploy verdict may deploy the flow."""
    return judged_flow_deployment(
        space_id, context_space, deploy_mode, node_ids, node_types,
        registered_node_types, wires, credentials_in_flow,
        dangerous_present, approved, message_limit_bytes,
        rate_limit_per_minute) == "deploy"
