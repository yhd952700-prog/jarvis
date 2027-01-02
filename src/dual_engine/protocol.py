"""Typed IPC contract for the JARVIS dual-engine Node sidecar.

This module is the Python half of the single IPC contract; the TypeScript
half lives in ``sidecar/src/protocol.ts`` and must mirror the constants,
schemas and error codes defined here.  The contract is deliberately small
and strict:

* every request/response is a JSON envelope with no unknown fields;
* method parameters and results are validated against JSON schemas on
  both sides (unknown fields are rejected, never ignored);
* requests are HMAC-SHA256 signed with a per-process random token and
  carry a timestamp plus nonce inside a bounded acceptance window, so a
  captured request cannot be replayed;
* responses are signed too, so the supervisor can tell the real sidecar
  from any other local process that happens to answer on the port;
* the sidecar is stateless with respect to business truth: it writes no
  files and keeps no ledger.  Python remains the single authority.

Upstream provenance (dual-engine security registration, 2026-12-19):
the five upstreams have no equivalent of this transport-auth seam --
OpenMausBot's Permission Broker (Apache-2.0,
``server/agent-tool-policy.ts`` + ``server/drivers/permission-command.ts``)
and OpenClaw's tool policy (MIT, ``src/agents/cli-runner/tool-policy.ts``)
govern *tool* permission decisions inside one process, not signed IPC
between two runtimes.  What is adapted from them is the broker form:
deny-by-default method allowlist (``METHOD_SCHEMAS`` is the allowlist;
unknown methods and unknown fields are refused, never passed through).
No upstream code is copied here, so no NOTICE obligation arises from
this module; OpenMausBot ``enterprise/`` was not consulted.  The HMAC /
nonce / loopback fence is the JARVIS-specific seam, guarded by the
negative tests in ``tests/test_dual_engine_sidecar.py``.  ``space_id``
is a reserved envelope field for the later Space layer: it is signed
like the rest of the envelope but MUST NOT be trusted for any
authorization decision until that layer lands and its negative tests
pass.
"""

from __future__ import annotations
from src.common.dual_engine_value import (
    clean_body,
    clean_identity,
    clean_loopback_host,
    clean_message,
    clean_node_version,
    clean_nonce,
    clean_request_id,
    clean_status,
    clean_timestamp_ms,
    clean_token,
)
from src.common.hash_chain import canonical_bytes
from src.common.schema_value import json_schema_or_none
from functools import partial

import copy
import hashlib
import hmac
import math
import json
import secrets
import time
import uuid
from dataclasses import dataclass
from enum import StrEnum
from typing import Any

# jsonschema imported lazily in _contract_validator() (cold-start
# 2026-12-29 line3): top-level import dragged jsonschema+specifications
# (~0.6s cumulative importtime) into gateway startup via judgement
# modules, though no envelope is validated during startup.

PROTOCOL_VERSION = 1
SIDECAR_VERSION = "1.0.0"
MIN_NODE_MAJOR = 24
#: 开发/现装运行时容忍下限（OpenClaw >=24.16<25 取严于 Paperclip）；
#: 随包 Node 钉版更高（24.24.0，Rakazo ^24.24），见
#: packaging/dual-engine-manifest.json。本机 v24.22.1 低于钉版但
#: 高于此下限，sidecar 可跑、差距如实登记，不假称已升钉版。
MIN_NODE_VERSION = (24, 16, 0)
MAX_NODE_VERSION_EXCLUSIVE = (25, 0, 0)
PINNED_NODE_VERSION = (24, 24, 0)
RPC_PATH = "/rpc"
MAX_BODY_BYTES = 1024 * 1024
TIMESTAMP_WINDOW_MS = 30_000
SIGNATURE_HEADER = "x-jarvis-signature"
SIGNATURE_PREFIX = "v1="


class ErrorCode(StrEnum):
    CONTRACT_INVALID = "CONTRACT_INVALID"
    CONTRACT_VERSION_MISMATCH = "CONTRACT_VERSION_MISMATCH"
    METHOD_UNKNOWN = "METHOD_UNKNOWN"
    AUTH_SIGNATURE_INVALID = "AUTH_SIGNATURE_INVALID"
    AUTH_TIMESTAMP_SKEW = "AUTH_TIMESTAMP_SKEW"
    AUTH_REPLAY = "AUTH_REPLAY"
    AUTH_TOKEN_MISSING = "AUTH_TOKEN_MISSING"
    NETWORK_NON_LOOPBACK = "NETWORK_NON_LOOPBACK"
    REQUEST_TOO_LARGE = "REQUEST_TOO_LARGE"
    REQUEST_TIMEOUT = "REQUEST_TIMEOUT"
    REQUEST_CANCELLED = "REQUEST_CANCELLED"
    SIDECAR_UNAVAILABLE = "SIDECAR_UNAVAILABLE"
    SIDECAR_STARTUP_FAILED = "SIDECAR_STARTUP_FAILED"
    # Startup exceeded its time budget (verify/ready/handshake):
    # transient under load, unlike the deterministic failures
    # above (missing runtime/entry, version mismatch). The
    # supervisor retries only this class on first start; every
    # other startup failure lands FAILED in one attempt.
    SIDECAR_STARTUP_TIMEOUT = "SIDECAR_STARTUP_TIMEOUT"
    NODE_VERSION_UNSUPPORTED = "NODE_VERSION_UNSUPPORTED"
    INTERNAL = "INTERNAL"


class SidecarError(Exception):
    """Typed error crossing (or describing) the sidecar boundary."""

    def __init__(
        self,
        code: ErrorCode | str,
        message: str,
        *,
        retryable: bool = False,
        status: int | None = None,
    ) -> None:
        # 形状判定（dual-engine-check）：垃圾 code/message/retryable/
        # status 不骑行进错误面（含敏感字段的容器 repr），人话拒绝。
        if type(code) is ErrorCode:
            judged_code = code
        elif type(code) is str:
            try:
                judged_code = ErrorCode(code)
            except ValueError:
                raise ValueError("invalid sidecar error code") from None
        else:
            raise ValueError("invalid sidecar error code")
        judged_message = clean_message(message)
        if judged_message is None:
            raise ValueError("invalid sidecar error message")
        if type(retryable) is not bool:
            raise ValueError("invalid sidecar error retryable flag")
        judged_status = clean_status(status)
        if judged_status == -1:
            raise ValueError("invalid sidecar error status")
        super().__init__(judged_message)
        self.code = judged_code
        self.message = judged_message
        self.retryable = retryable
        self.status = judged_status

    def __repr__(self) -> str:  # never includes secrets by construction
        return (
            f"SidecarError(code={self.code.value!r}, "
            f"message={self.message!r}, retryable={self.retryable!r}, "
            f"status={self.status!r})"
        )


# --------------------------------------------------------------------------
# JSON schemas (mirrored in sidecar/src/protocol.ts)
# --------------------------------------------------------------------------

_EMPTY_PARAMS: dict[str, Any] = {
    "type": "object",
    "properties": {},
    "additionalProperties": False,
}


def _op_method(space_min_length: int) -> dict[str, Any]:
    """Op-dispatch methods share one params/result shape (mirror of
    sidecar/src/protocol.ts opMethod)."""
    return {
        "params": {
            "type": "object",
            "required": ["space_id", "op", "payload"],
            "properties": {
                "space_id": {
                    "type": "string",
                    "minLength": space_min_length,
                    "maxLength": 128,
                },
                "op": {"type": "string", "minLength": 1, "maxLength": 64},
                "payload": {"type": "object"},
            },
            "additionalProperties": False,
        },
        "result": {
            "type": "object",
            "required": ["outcome"],
            "properties": {"outcome": {"type": "object"}},
            "additionalProperties": False,
        },
    }


METHOD_SCHEMAS: dict[str, dict[str, Any]] = {
    "handshake": {
        "params": _EMPTY_PARAMS,
        "result": {
            "type": "object",
            "required": [
                "protocol",
                "sidecar_version",
                "node_version",
                "pid",
                "methods",
                "stateless",
                "uptime_ms",
            ],
            "properties": {
                "protocol": {"const": PROTOCOL_VERSION},
                "sidecar_version": {
                    "type": "string",
                    "pattern": r"^\d+\.\d+\.\d+$",
                },
                "node_version": {
                    "type": "string",
                    "pattern": r"^v\d+\.\d+\.\d+$",
                },
                "pid": {"type": "integer", "minimum": 1},
                "methods": {
                    "type": "array",
                    "items": {"type": "string", "minLength": 1},
                    "minItems": 1,
                },
                "stateless": {"const": True},
                "uptime_ms": {"type": "integer", "minimum": 0},
            },
            "additionalProperties": False,
        },
    },
    "health": {
        "params": _EMPTY_PARAMS,
        "result": {
            "type": "object",
            "required": ["status", "uptime_ms", "in_flight", "rss_bytes"],
            "properties": {
                "status": {"enum": ["ok"]},
                "uptime_ms": {"type": "integer", "minimum": 0},
                "in_flight": {"type": "integer", "minimum": 0},
                "rss_bytes": {"type": "integer", "minimum": 0},
            },
            "additionalProperties": False,
        },
    },
    "probe.echo": {
        "params": {
            "type": "object",
            "required": ["message"],
            "properties": {
                "message": {"type": "string", "maxLength": 4096},
                "delay_ms": {
                    "type": "integer",
                    "minimum": 0,
                    "maximum": 10_000,
                },
            },
            "additionalProperties": False,
        },
        "result": {
            "type": "object",
            "required": ["message", "delay_ms"],
            "properties": {
                "message": {"type": "string", "maxLength": 4096},
                "delay_ms": {
                    "type": "integer",
                    "minimum": 0,
                    "maximum": 10_000,
                },
            },
            "additionalProperties": False,
        },
    },
    "computer.recovery": _op_method(1),
    "computer.idle": _op_method(1),
    "security.sandbox_validate": _op_method(1),
    "security.tool_policy": _op_method(1),
    "computer.lease": _op_method(1),
    "approval.validate": _op_method(1),
    "routines.schedule": _op_method(1),
    "routines.natural": _op_method(1),
    "budget.policy": _op_method(1),
    "account.email": _op_method(1),
    "member.policy": _op_method(1),
    "message.pages": _op_method(1),
    "skill.draft": _op_method(1),
    "skill.package": _op_method(1),
    "workflow.definition": _op_method(1),
    "reminders.parse": _op_method(1),
    "bot.patrol": _op_method(1),
    "audit.reconcile": _op_method(1),
    "data.retention": _op_method(1),
    "knowledge.abstention": _op_method(1),
    "review.debate": _op_method(1),
    "license.assessment": _op_method(1),
    "version.change": _op_method(1),
    "intel.proposal": _op_method(1),
    "probation.gate": _op_method(1),
    "intel.capability": _op_method(1),
    "vendor.preset": _op_method(1),
    "forecast.series": _op_method(1),
    "stats.descriptive": _op_method(1),
    "artifacts.report": _op_method(1),
    "rate.judgement": _op_method(1),
    "evaluation.metrics": _op_method(1),
    "evaluation.agreement": _op_method(1),
    "ops.token_report": _op_method(1),
    "evaluation.report": _op_method(1),
    "fleet.status": _op_method(1),
    "radar.assessment": _op_method(1),
    "cost.anomaly": _op_method(1),
    "sizing.estimate": _op_method(1),
    "l10k.benchmark": _op_method(1),
    "planner.contract": _op_method(1),
    "key.limit": _op_method(1),
    "governance.dispatch": _op_method(1),
    "automation.gate": _op_method(1),
    "resource.steward": _op_method(1),
    "retention.policy": _op_method(1),
    "retention.planning": _op_method(1),
    "avatar.presentation": _op_method(1),
    "update.channel": _op_method(1),
    "update.policy": _op_method(1),
    "release.record": _op_method(1),
    "compat.matrix": _op_method(1),
    "support.ticket": _op_method(1),
    "plugin.migration": _op_method(1),
    "twa.status": _op_method(1),
    "voice.settings": _op_method(1),
    "goal.notify": _op_method(1),
    "push.ledger": _op_method(1),
    "ops.backend_d": _op_method(1),
    "ops.overview": _op_method(1),
    "ops.daily_summary": _op_method(1),
    "ops.balance_alerts": _op_method(1),
    "search.fusion": _op_method(1),
    "evidence.chain": _op_method(1),
    "dashboard.analytics": _op_method(1),
    "usage.grouping": _op_method(1),
    "ops.drilldown": _op_method(1),
    "ops.activity": _op_method(1),
    "ops.guard": _op_method(1),
    "ops.fleet": _op_method(1),
    "rss.status": _op_method(1),
    "connectivity.status": _op_method(1),
    "reasoning.params": _op_method(1),
    "model.pick": _op_method(1),
    "routing.quality": _op_method(1),
    "verification.verdict": _op_method(1),
    "roster.payload": _op_method(1),
    "local.model": _op_method(1),
    "status.render": _op_method(1),
    "health.judgement": _op_method(1),
    "benchmark.judgement": _op_method(1),
    "layout.ratios": _op_method(1),
    "knowledge.gate": _op_method(1),
    "verification.checklist": _op_method(1),
    "delegation.registry": _op_method(1),
    "golden.gate": _op_method(1),
    "alert.rule": _op_method(1),
    "deletion.proof": _op_method(1),
    "breach.window": _op_method(1),
    "selfupgrade.state": _op_method(1),
    "backup.retention": _op_method(1),
    "decision.twin": _op_method(1),
    "working.memory": _op_method(1),
    "golden.regression": _op_method(1),
    "model.discovery": _op_method(1),
    "upgrade.separation": _op_method(1),
    "upgrade.console_contract": _op_method(1),
    "selfmod.evidence": _op_method(1),
    "voice.subtitle_segments": _op_method(1),
    "export.safe_name": _op_method(1),
    "notify.shorten": _op_method(1),
    "briefing.speech": _op_method(1),
    "utf16.slice": _op_method(1),
    "assignment.select": _op_method(1),
    "orchestration.aggregate": _op_method(1),
    "skill.usage": _op_method(1),
    "skill.manifest": _op_method(1),
    "economy.billing": _op_method(1),
    "usage.report": _op_method(1),
    "forecast.presentation": _op_method(1),
    "metrics.scenario_defaults": _op_method(1),
    "metrics.anomaly_thresholds": _op_method(1),
    "metrics.task_dimensions": _op_method(1),
    "metrics.usage_spend": _op_method(1),
    "evaluation.aggregate": _op_method(1),
    "memory.sleep": _op_method(1),
    "death.diagnosis": _op_method(1),
    "teach.draft": _op_method(1),
    "log.cluster": _op_method(1),
    "contract.expiry": _op_method(1),
    "inbox.triage": _op_method(1),
    "ledger.judgement": _op_method(1),
    "documents.limits": _op_method(1),
    "mcp.presets": _op_method(1),
    "offline.status": _op_method(1),
    "chat.nav": _op_method(1),
    "owner.entries": _op_method(1),
    "plugins.list": _op_method(1),
    "meetings.link": _op_method(1),
    "projects.summary": _op_method(1),
    "connectapps.summary": _op_method(1),
    "employees.quality": _op_method(1),
    "team.summary": _op_method(1),
    "upstream.error": _op_method(1),
    "file.classify": _op_method(1),
    "model.failure": _op_method(1),
    "difficulty.classify": _op_method(1),
    "perception.judgement": _op_method(1),
    "rebuttal.judgement": _op_method(1),
    "routine.config": _op_method(1),
    "office.layout": _op_method(1),
    "registry.fields": _op_method(1),
    "scenario.validation": _op_method(1),
    "org.snapshot": _op_method(1),
    "seo.structure": _op_method(1),
    "org.template": _op_method(1),
    "skill.dependency": _op_method(1),
    "skill.record": _op_method(1),
    "skill.draft_review": _op_method(1),
    "knowledge.chunk": _op_method(1),
    "upgrade.file_manifest": _op_method(1),
    "markdown.structure": _op_method(1),
    "content.patrol": _op_method(1),
    "research.deep": _op_method(1),
    "cost.cli": _op_method(1),
    "org.cli": _op_method(1),
    "solution.cli": _op_method(1),
    "reminders.cli": _op_method(1),
    "plan.steps": _op_method(1),
    "radar.ingest": _op_method(1),
    "evaluation.llm_eval": _op_method(1),
    "code.graph": _op_method(1),
    "briefing.morning": _op_method(1),
    "brief.daily": _op_method(1),
    "chaos.drill": _op_method(1),
    "cost.metering": _op_method(1),
    "suggest.c": _op_method(1),
    "github.digest": _op_method(1),
    "shell.cli": _op_method(1),
    "media.image": _op_method(1),
    "media.video": _op_method(1),
    "pdf.render": _op_method(1),
    "llm.json": _op_method(1),
    "barcode.decode": _op_method(1),
    "intel.budget": _op_method(1),
    "system.jobs": _op_method(1),
    "intel.weekly": _op_method(1),
    "cost.anomaly_job": _op_method(1),
    "scheduler.tick_trigger": _op_method(1),
    "voice.translate": _op_method(1),
    "ocr.judgement": _op_method(1),
    "voice.diarization": _op_method(1),
    "voice.audio_decode": _op_method(1),
    "voice.tts": _op_method(1),
    "session.lifecycle": _op_method(1),
    "brand.judgement": _op_method(1),
    "skill.frontmatter": _op_method(1),
    "name.clean": _op_method(1),
    "datetime.tool": _op_method(1),
    "knowledge.filetype": _op_method(1),
    "memory.tool": _op_method(1),
    "file.tool": _op_method(1),
    "code.runner": _op_method(1),
    "research.tool": _op_method(1),
    "media.tool": _op_method(1),
    "plugin.tool": _op_method(1),
    "deep_research.tool": _op_method(1),
    "builtin.wrapper": _op_method(1),
    "byte.format": _op_method(1),
    "csv.guard": _op_method(1),
    "pkce.verifier": _op_method(1),
    "date.shape": _op_method(1),
    "multipart.form": _op_method(1),
    "canary.gate": _op_method(1),
    "capacity.budget": _op_method(1),
    "disk.full": _op_method(1),
    "semver.judgement": _op_method(1),
    "dr.readiness": _op_method(1),
    "causal.world": _op_method(1),
    "office.scheduling": _op_method(1),
    "office.meeting": _op_method(1),
    "office.doc_comments": _op_method(1),
    "life.study": _op_method(1),
    "data.anomaly": _op_method(1),
    "data.report": _op_method(1),
    "topo.sort": _op_method(1),
    "edge.readiness": _op_method(1),
    "collab.edit": _op_method(1),
    "adapter.catalog": _op_method(1),
    "connections.status": _op_method(1),
    "computer.status": _op_method(1),
    "skill.library": _op_method(1),
    "data.market_intel": _op_method(1),
    "security.phishing": _op_method(1),
    "backup.path_rewrite": _op_method(1),
    "memory.cli": _op_method(1),
    "voice.simultaneous": _op_method(1),
    "support.draft": _op_method(1),
    "email.rules": _op_method(1),
    "opinion.monitor": _op_method(1),
    "contract.review": _op_method(1),
    "social.queue": _op_method(1),
    "music.playlists": _op_method(1),
    "agent.cli": _op_method(1),
    "skill.binding": _op_method(1),
    "rss.subscription": _op_method(1),
    "correction.rules": _op_method(1),
    "health.remind": _op_method(1),
    "supplier.compare": _op_method(1),
    "intel.report": _op_method(1),
    "model.registry": _op_method(1),
    "ai.distill_retrieval": _op_method(1),
    "reasoning.chain_of_thought": _op_method(1),
    "reasoning.deductive": _op_method(1),
    "media.image_format": _op_method(1),
    "desktop.firewall": _op_method(1),
    "desktop.about": _op_method(1),
    "music.metadata": _op_method(1),
    "music.midi": _op_method(1),
    "ops.ingest_job": _op_method(1),
    "ops.event_json_safe": _op_method(1),
    "ops.signal_coalesce": _op_method(1),
    "ops.kernels_registry_lookup": _op_method(1),
    "ops.kernels_init_shutdown": _op_method(1),
    "ops.kernels_transition": _op_method(1),
    "ops.kernels_drive_all": _op_method(1),
    "ops.kernels_snapshot": _op_method(1),
    "ops.kernels_lifecycle": _op_method(1),
    "ops.alerts_list": _op_method(1),
    "ops.owner_summary": _op_method(1),
    "data.competitor_watch": _op_method(1),
    "office.invoice_fields": _op_method(1),
    "intel.recommend_intent": _op_method(1),
    "intel.evaluate_plan": _op_method(1),
    "context.budget": _op_method(1),
    "intel.decision": _op_method(1),
    "ratio.value": _op_method(1),
    "duration.value": _op_method(1),
    "pitch.value": _op_method(1),
    "timbre.value": _op_method(1),
    "rate.value": _op_method(1),
    "delivery.value": _op_method(1),
    "callback.value": _op_method(1),
    "price.value": _op_method(1),
    "speech.value": _op_method(1),
    "voice.value": _op_method(1),
    "budget.value": _op_method(1),
    "cost.value": _op_method(1),
    "checkpoint.value": _op_method(1),
    "usage.value": _op_method(1),
    "remote.value": _op_method(1),
    "circuit.value": _op_method(1),
    "warning.value": _op_method(1),
    "volume.value": _op_method(1),
    "bool.value": _op_method(1),
    "count.value": _op_method(1),
    "size.value": _op_method(1),
    "money.amount": _op_method(1),
    "list.pagination": _op_method(1),
    "security.expiry": _op_method(1),
    "pool.bounds": _op_method(1),
    "error.detail": _op_method(1),
    "security.acl": _op_method(1),
    "security.totp": _op_method(1),
    "tech.api_debug": _op_method(1),
    "tech.db_guard": _op_method(1),
    "money.time": _op_method(1),
    "space.legacy_claim": _op_method(1),
    "security.upload_scan": _op_method(1),
    "calendar.store": _op_method(1),
    "office.esign": _op_method(1),
    "life.household": _op_method(1),
    "life.shopping": _op_method(1),
    "life.trips": _op_method(1),
    "cost_routing.grade": _op_method(1),
    "avatar_id.validate": _op_method(1),
    "desktop.no_window_flags": _op_method(1),
    "listeners.remove": _op_method(1),
    "alerts.sinks": _op_method(1),
    "gateway.stop_log": _op_method(1),
    "window.icon": _op_method(1),
    "tray.icons": _op_method(1),
    "upgrade.version": _op_method(1),
    "html.text": _op_method(1),
    "link.header": _op_method(1),
    "web.extract": _op_method(1),
    "center.status": _op_method(1),
    "iso.time": _op_method(1),
    "artifacts.cli": _op_method(1),
    "search.tokens": _op_method(1),
    "intel.correction": _op_method(1),
    "build.info": _op_method(1),
    "dependency.probe": _op_method(1),
    "sqlite.no_mmap": _op_method(1),
    "process.pid_probe": _op_method(1),
    "system.metrics": _op_method(1),
    "hooks.dead_letter": _op_method(1),
    "stats.percentile": _op_method(1),
    "batch.chunked": _op_method(1),
    "window.sliding": _op_method(1),
    "archive.dated": _op_method(1),
    "text.decode": _op_method(1),
    "life.care": _op_method(1),
    "voice.turns": _op_method(1),
    "office.business_card": _op_method(1),
    "survey.analysis": _op_method(1),
    "feature.flags": _op_method(1),
    "text.table": _op_method(1),
    "upload.resumable": _op_method(1),
    "media.image_batch": _op_method(1),
    "intel.graph_summary": _op_method(1),
    "activity.rows": _op_method(1),
    "team.reconcile": _op_method(1),
    "voice.vad": _op_method(1),
    "voice.stt": _op_method(1),
    "task.priority": _op_method(1),
    "reminder.settings": _op_method(1),
    "scheduler.daily_run": _op_method(1),
    "scheduler.interval_chain": _op_method(1),
    # Runtime contract only (agent.step unwired, fail-closed in
    # sidecar dispatchRuntime; Python mirror guard in
    # src/dual_engine/runtime.py validate_runtime_job).
    "runtime.agent": _op_method(1),
    "computer.lifecycle": _op_method(0),
    "approval.face": _op_method(0),
    "system.idle_sweep": {
        # System op: no Space of its own; see sidecar/src/protocol.ts.
        "params": {
            "type": "object",
            "required": ["payload"],
            "properties": {"payload": {"type": "object"}},
            "additionalProperties": False,
        },
        "result": {
            "type": "object",
            "required": ["outcome"],
            "properties": {"outcome": {"type": "object"}},
            "additionalProperties": False,
        },
    },
    "system.lease_pure": {
        "params": {
            "type": "object",
            "required": ["op", "payload"],
            "properties": {
                "op": {"type": "string", "minLength": 1, "maxLength": 64},
                "payload": {"type": "object"},
            },
            "additionalProperties": False,
        },
        "result": {
            "type": "object",
            "required": ["outcome"],
            "properties": {"outcome": {"type": "object"}},
            "additionalProperties": False,
        },
    },
    # Stateless job execution absorbed from the governance B-15 job
    # contract (takeover shard D): immutable envelope, capability
    # allowlist (js.syntax_check), no state written. space_id optional
    # passthrough; a claimed Space must be carried in the signed
    # envelope and match it (enforced in server dispatch).
    "job.execute": {
        "params": {
            "type": "object",
            "required": ["bot_id", "task_id", "session_id",
                         "idempotency_key", "capability", "deadline_ms"],
            "properties": {
                "bot_id": {"type": "string", "minLength": 1, "maxLength": 128},
                "task_id": {"type": "string", "minLength": 1, "maxLength": 128},
                "session_id": {"type": "string", "minLength": 1, "maxLength": 128},
                "idempotency_key": {"type": "string", "minLength": 1, "maxLength": 128},
                "capability": {"type": "string", "minLength": 1, "maxLength": 64},
                "deadline_ms": {"type": "number", "minimum": 0},
                "space_id": {"type": "string", "minLength": 1, "maxLength": 128},
                "payload": {"type": "object"},
            },
            "additionalProperties": False,
        },
        "result": {
            "type": "object",
            "required": ["task_id", "idempotency_key", "capability",
                         "output", "elapsed_ms", "state_written"],
            "properties": {
                "task_id": {"type": "string", "minLength": 1},
                "idempotency_key": {"type": "string", "minLength": 1},
                "capability": {"type": "string", "minLength": 1},
                "output": {"type": "object"},
                "elapsed_ms": {"type": "integer", "minimum": 0},
                "state_written": {"const": False},
            },
            "additionalProperties": False,
        },
    },
    "shutdown": {
        "params": _EMPTY_PARAMS,
        "result": {
            "type": "object",
            "required": ["status"],
            "properties": {"status": {"enum": ["shutting_down"]}},
            "additionalProperties": False,
        },
    },
}

# State-write methods do not exist in this contract (B-15 anti
# double-write): task/session/approval truth lives only in Python.
# Mirrored in sidecar/src/protocol.ts (parity test locks the set).
FORBIDDEN_STATE_WRITE_METHODS: frozenset[str] = frozenset({
    "state.write", "task.create", "task.update", "task.delete",
    "session.create", "session.update", "session.delete",
    "approval.decide", "approval.create",
})

REQUEST_ENVELOPE_SCHEMA: dict[str, Any] = {
    "type": "object",
    "required": ["protocol", "id", "method", "params", "timestamp_ms", "nonce"],
    "properties": {
        "protocol": {"const": PROTOCOL_VERSION},
        "id": {"type": "string", "minLength": 1, "maxLength": 128},
        "method": {"type": "string", "minLength": 1, "maxLength": 128},
        "params": {"type": "object"},
        "timestamp_ms": {"type": "integer", "minimum": 0},
        "nonce": {"type": "string", "minLength": 16, "maxLength": 128},
        # Space layer: signed. Space-scoped op methods (incl.
        # budget.policy) require envelope == params.space_id; a payload
        # claiming a Space (approval.face/computer.lifecycle spaceId)
        # must claim that same Space and carry it in the envelope;
        # system.* refuse an envelope Space; spaceless methods accept
        # it as the reserved field, never trusted for authorization.
        "space_id": {"type": "string", "minLength": 1, "maxLength": 128},
    },
    "additionalProperties": False,
}

_ERROR_SCHEMA: dict[str, Any] = {
    "type": "object",
    "required": ["code", "message", "retryable"],
    "properties": {
        "code": {"type": "string", "pattern": r"^[A-Z][A-Z_]*$"},
        "message": {"type": "string", "maxLength": 512},
        "retryable": {"type": "boolean"},
    },
    "additionalProperties": False,
}


# jsonschema is the sole validator for this IPC contract (2026-12-19
# global expansion batch 7 shard B, replacing the hand-written JSON
# Schema subset recursion that lived here; MIT, already in the lock as
# jsonschema==4.26.0).  One strictness pin is kept from the hand-written
# contract: a float is never an integer (JSON Schema proper accepts
# 1.0), so timestamp_ms/pid/uptime_ms cannot be smuggled as floats.
# bool is already excluded from integer/number by jsonschema itself.
def _is_finite_number(_checker: Any, value: Any) -> bool:
    # NaN/Inf are not JSON numbers: NaN passes every min/max bound.
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return False
    return isinstance(value, int) or math.isfinite(value)


_CONTRACT_VALIDATOR = None


def _contract_validator():
    global _CONTRACT_VALIDATOR
    if _CONTRACT_VALIDATOR is None:
        from jsonschema import Draft202012Validator, validators
        _CONTRACT_VALIDATOR = validators.extend(
            Draft202012Validator,
            type_checker=Draft202012Validator.TYPE_CHECKER.redefine_many({
                "integer": lambda _checker, value: isinstance(value, int)
                and not isinstance(value, bool),
                "number": _is_finite_number,
            }),
        )
    return _CONTRACT_VALIDATOR


# Judged-schema cache for the module-constant contract schemas
# (database-b8d47f4973ec): validate() re-judged the schema
# itself (json_schema_or_none deep walk) on every IPC call --
# params + envelope + result, three schema walks per history
# read inside the 20-concurrent mount. Only schemas registered
# by identity below (the METHOD_SCHEMAS params/result dicts,
# REQUEST_ENVELOPE_SCHEMA, _ERROR_SCHEMA -- module constants
# nobody may mutate) reuse their judged copy; any other schema
# object is judged fresh every call, so a caller mutating its
# own schema dict between calls can never ride a stale verdict.
# The validator instance is still built per call.
_REGISTERED_SCHEMAS: dict[int, dict[str, Any]] | None = None
_JUDGED_SCHEMA_CACHE: dict[int, dict[str, Any]] = {}


def _registered_schema(schema: Any) -> bool:
    global _REGISTERED_SCHEMAS
    if _REGISTERED_SCHEMAS is None:
        registered: dict[int, dict[str, Any]] = {}
        for entry in METHOD_SCHEMAS.values():
            for face in ("params", "result"):
                face_schema = entry.get(face)
                if type(face_schema) is dict:
                    registered[id(face_schema)] = face_schema
        registered[id(REQUEST_ENVELOPE_SCHEMA)] = \
            REQUEST_ENVELOPE_SCHEMA
        registered[id(_ERROR_SCHEMA)] = _ERROR_SCHEMA
        _REGISTERED_SCHEMAS = registered
    return _REGISTERED_SCHEMAS.get(id(schema)) is schema


def _judged_schema(schema: Any) -> dict[str, Any] | None:
    if type(schema) is dict and _registered_schema(schema):
        judged = _JUDGED_SCHEMA_CACHE.get(id(schema))
        if judged is None:
            judged = json_schema_or_none(schema)
            if judged is not None:
                _JUDGED_SCHEMA_CACHE[id(schema)] = judged
        return judged
    return json_schema_or_none(schema)


def validate(schema: dict[str, Any], value: Any, path: str = "$") -> None:
    """Validate ``value`` against a JSON schema (jsonschema authority).

    Raises :class:`SidecarError` with ``CONTRACT_INVALID`` on the first
    violation, located as ``$.field[index].field``.  Unknown object
    fields are rejected whenever the schema sets
    ``additionalProperties: false``.  Error reasons never echo the
    offending value (only schema-side expectations and field names),
    so a rejected envelope cannot leak its payload into logs.
    """
    if not isinstance(path, str) or len(path) > 200 \
            or "\n" in path or "\r" in path:
        path = "$"
    judged = _judged_schema(schema)
    if judged is None:
        raise SidecarError(
            ErrorCode.CONTRACT_INVALID, f"{path}: invalid schema"
        )
    try:
        errors = list(_contract_validator()(judged).iter_errors(value))
    except Exception:
        # A bogus type/pattern/$ref or garbage keyword shape fails
        # closed, never leaks the library exception to the caller.
        raise SidecarError(
            ErrorCode.CONTRACT_INVALID, f"{path}: invalid schema"
        ) from None
    if not errors:
        return
    error = min(
        errors,
        key=lambda e: (len(e.absolute_path), str(list(e.absolute_path))),
    )
    location = path
    for part in error.absolute_path:
        if isinstance(part, int):
            location += f"[{part}]"
        elif isinstance(part, str) and len(part) <= 128 \
                and "\n" not in part and "\r" not in part:
            location += f".{part}"
        else:
            location += ".<field>"
    if error.validator == "additionalProperties":
        # The library message names payload keys; never echo them.
        reason = "unknown fields are not allowed"
    elif error.validator == "required":
        # Names schema-side fields only, never values.
        reason = error.message[:512]
    elif error.validator == "type":
        reason = f"must be of type {error.validator_value!r}"
    elif error.validator == "const":
        reason = f"must equal {error.validator_value!r}"
    elif error.validator == "enum":
        reason = f"must be one of {error.validator_value!r}"
    else:
        reason = f"violates {error.validator!r} constraint"
    raise SidecarError(ErrorCode.CONTRACT_INVALID, f"{location}: {reason}")


def _method_schema_ref(method: str) -> dict[str, Any]:
    """Registered schema dict itself (internal validate only).

    Same refusals as method_schema; the returned dict is a
    module constant and must never be mutated or handed out --
    validate() recognises it by identity for its judged-schema
    cache. External callers keep the deepcopy face below.
    """
    if type(method) is str and method in FORBIDDEN_STATE_WRITE_METHODS:
        raise SidecarError(
            ErrorCode.METHOD_UNKNOWN,
            "state-write method is not in the dual-engine "
            "contract: task/session/approval truth lives only in "
            "the Python main engine (anti double-write)",
        )
    if type(method) is not str or not method or len(method) > 128 \
            or "\n" in method or "\r" in method:
        raise SidecarError(ErrorCode.METHOD_UNKNOWN, "unknown method")
    try:
        return METHOD_SCHEMAS[method]
    except KeyError:
        raise SidecarError(
            ErrorCode.METHOD_UNKNOWN, "unknown method"
        ) from None


def method_schema(method: str) -> dict[str, Any]:
    # Deep copy: a caller mutating the returned schema must not
    # rewrite the contract for every later request. Refusals
    # (forbidden state-write / unknown) live in _method_schema_ref.
    return copy.deepcopy(_method_schema_ref(method))


# --------------------------------------------------------------------------
# Signing
# --------------------------------------------------------------------------


canonical_json = partial(canonical_bytes, ensure_ascii=False)


def _hmac_hex(token: str, message: bytes) -> str:
    judged = clean_token(token)
    if judged is None or clean_body(message) is None:
        raise SidecarError(
            ErrorCode.AUTH_TOKEN_MISSING, "sidecar token is missing"
        )
    return hmac.new(
        judged.encode("utf-8"), message, hashlib.sha256).hexdigest()


def sign_request(token: str, body: bytes, timestamp_ms: int, nonce: str) -> str:
    if clean_body(body) is None \
            or clean_timestamp_ms(timestamp_ms) is None \
            or clean_nonce(nonce) is None:
        raise SidecarError(
            ErrorCode.CONTRACT_INVALID, "invalid request signing input")
    digest = hashlib.sha256(body).hexdigest()
    message = f"POST\n{RPC_PATH}\n{timestamp_ms}\n{nonce}\n{digest}".encode()
    return SIGNATURE_PREFIX + _hmac_hex(token, message)


def sign_response(token: str, request_id: str, body: bytes) -> str:
    if clean_body(body) is None or clean_request_id(request_id) is None:
        raise SidecarError(
            ErrorCode.CONTRACT_INVALID, "invalid response signing input")
    digest = hashlib.sha256(body).hexdigest()
    message = f"RESPONSE\n{request_id}\n{digest}".encode()
    return SIGNATURE_PREFIX + _hmac_hex(token, message)


def verify_response_signature(
    token: str, request_id: str, body: bytes, header_value: str | None
) -> bool:
    if type(header_value) is not str or not header_value \
            or len(header_value) > 256 \
            or clean_token(token) is None \
            or clean_request_id(request_id) is None \
            or clean_body(body) is None:
        return False
    expected = sign_response(token, request_id, body)
    return hmac.compare_digest(expected, header_value.strip())


@dataclass(frozen=True)
class SignedRequest:
    request_id: str
    body: bytes
    headers: dict[str, str]


def build_request(
    method: str,
    params: dict[str, Any] | None,
    token: str,
    *,
    request_id: str | None = None,
    timestamp_ms: int | None = None,
    nonce: str | None = None,
    space_id: str | None = None,
) -> SignedRequest:
    """Build and sign one RPC request, validating params first."""
    schema = _method_schema_ref(method)
    if params is not None and type(params) is not dict:
        raise SidecarError(
            ErrorCode.CONTRACT_INVALID, "invalid request params")
    params = {} if params is None else params
    validate(schema["params"], params, "$.params")
    if request_id is None:
        request_id = uuid.uuid4().hex
    if clean_request_id(request_id) is None:
        raise SidecarError(
            ErrorCode.CONTRACT_INVALID, "invalid request id")
    timestamp_ms = (
        int(time.time() * 1000) if timestamp_ms is None else timestamp_ms
    )
    if clean_timestamp_ms(timestamp_ms) is None:
        raise SidecarError(
            ErrorCode.CONTRACT_INVALID, "invalid request timestamp")
    if nonce is None:
        nonce = secrets.token_hex(16)
    if clean_nonce(nonce) is None:
        raise SidecarError(
            ErrorCode.CONTRACT_INVALID, "invalid request nonce")
    if space_id is not None and clean_identity(space_id) is None:
        raise SidecarError(
            ErrorCode.CONTRACT_INVALID, "invalid request space")
    envelope = {
        "protocol": PROTOCOL_VERSION,
        "id": request_id,
        "method": method,
        "params": params,
        "timestamp_ms": timestamp_ms,
        "nonce": nonce,
    }
    if space_id is not None:
        envelope["space_id"] = space_id
    validate(REQUEST_ENVELOPE_SCHEMA, envelope)
    body = canonical_json(envelope)
    if len(body) > MAX_BODY_BYTES:
        raise SidecarError(
            ErrorCode.REQUEST_TOO_LARGE, "request body exceeds limit"
        )
    headers = {
        "Content-Type": "application/json",
        "Content-Length": str(len(body)),
        SIGNATURE_HEADER: sign_request(token, body, timestamp_ms, nonce),
    }
    return SignedRequest(request_id=request_id, body=body, headers=headers)


def parse_response(
    body: bytes,
    *,
    expected_id: str,
    token: str,
    signature_header: str | None,
    status: int,
    method: str,
) -> dict[str, Any]:
    """Verify signature + envelope, return the validated result object."""
    if clean_status(status) == -1 or status is None \
            or clean_request_id(expected_id) is None \
            or clean_body(body) is None \
            or type(method) is not str:
        raise SidecarError(
            ErrorCode.CONTRACT_INVALID, "invalid response envelope input")
    if not verify_response_signature(token, expected_id, body, signature_header):
        raise SidecarError(
            ErrorCode.AUTH_SIGNATURE_INVALID,
            "sidecar response signature verification failed",
            status=status,
        )

    from src.common.json_codec import strict_object_pairs as _no_duplicates

    def _reject_constant(name):
        raise ValueError("non-JSON constant")

    try:
        envelope = json.loads(
            body.decode("utf-8"),
            object_pairs_hook=_no_duplicates,
            parse_constant=_reject_constant)
    except (UnicodeDecodeError, json.JSONDecodeError, ValueError,
            RecursionError):
        raise SidecarError(
            ErrorCode.CONTRACT_INVALID, "sidecar response is not valid JSON",
            status=status,
        ) from None
    if not isinstance(envelope, dict):
        raise SidecarError(
            ErrorCode.CONTRACT_INVALID, "sidecar response is not an object",
            status=status,
        )
    keys = set(envelope)
    if keys not in (
        {"protocol", "id", "ok", "result"},
        {"protocol", "id", "ok", "error"},
    ):
        raise SidecarError(
            ErrorCode.CONTRACT_INVALID,
            "sidecar response envelope has unknown or missing fields",
            status=status,
        )
    if type(envelope["protocol"]) is not int \
            or envelope["protocol"] != PROTOCOL_VERSION:
        raise SidecarError(
            ErrorCode.CONTRACT_VERSION_MISMATCH,
            "sidecar protocol version mismatch",
            status=status,
        )
    if envelope["id"] != expected_id:
        raise SidecarError(
            ErrorCode.CONTRACT_INVALID, "sidecar response id mismatch",
            status=status,
        )
    if envelope["ok"] is True and "result" in envelope:
        result = envelope["result"]
        validate(_method_schema_ref(method)["result"], result, "$.result")
        return result
    if envelope["ok"] is False and "error" in envelope:
        validate(_ERROR_SCHEMA, envelope["error"], "$.error")
        error = envelope["error"]
        try:
            code = ErrorCode(error["code"])
        except ValueError:
            code = ErrorCode.INTERNAL
        # The message is sidecar-supplied text from the one
        # process that knows the token: never propagate it with
        # the token embedded into callers/logs/last_error (the
        # validate() no-echo rule, applied to error text).
        raw_message = error["message"]
        message = raw_message if type(raw_message) is str else ""
        if type(token) is str and token:
            message = message.replace(token, "[redacted]")
        if clean_message(message) is None:
            message = "sidecar error"
        raise SidecarError(
            code,
            message,
            retryable=error["retryable"] is True,
            status=status,
        )
    raise SidecarError(
        ErrorCode.CONTRACT_INVALID, "sidecar response ok/result mismatch",
        status=status,
    )


# --------------------------------------------------------------------------
# Environment fences
# --------------------------------------------------------------------------


def is_loopback_host(host: str) -> bool:
    """True only for literal loopback IPs (no DNS names, by design)."""
    return clean_loopback_host(host) is not None


def parse_node_version(text: str) -> tuple[int, int, int]:
    version = clean_node_version(text)
    if version is None:
        # No echo of the untrusted text: on the spawn path it is a
        # ready-line field from the child that knows the token.
        raise SidecarError(
            ErrorCode.NODE_VERSION_UNSUPPORTED,
            "cannot parse Node version from sidecar/runtime output",
        )
    return version


def require_supported_node(text: str) -> tuple[int, int, int]:
    version = parse_node_version(text)
    if not (MIN_NODE_VERSION <= version < MAX_NODE_VERSION_EXCLUSIVE):
        raise SidecarError(
            ErrorCode.NODE_VERSION_UNSUPPORTED,
            "Node >=24.16.0,<25 required (bundled pin 24.24.0), found v"
            f"{version[0]}.{version[1]}.{version[2]}",
        )
    return version
