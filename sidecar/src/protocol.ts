// Typed IPC contract for the JARVIS dual-engine Node sidecar.
//
// This is the TypeScript half of the single IPC contract; the Python
// half lives in src/dual_engine/protocol.py and must mirror the
// constants, schemas and error codes defined here. Zero third-party
// dependencies: only node:crypto. Types are erasable so Node >= 24 can
// run this file directly without a build step.
//
// Upstream provenance: adapted broker form only -- deny-by-default
// method allowlist after OpenMausBot Permission Broker (Apache-2.0,
// server/agent-tool-policy.ts, server/drivers/permission-command.ts)
// and OpenClaw tool policy (MIT, src/agents/cli-runner/tool-policy.ts).
// Neither upstream signs IPC between runtimes, so the HMAC/nonce/
// loopback fence is the JARVIS seam; no upstream code is copied and
// OpenMausBot enterprise/ was not consulted. space_id is reserved for
// the later Space layer: signed, but not trusted for authorization
// until that layer and its negative tests land.

import { createHash, createHmac, timingSafeEqual } from "node:crypto";

import { RUNTIME_METHOD_SCHEMA } from "./runtime/runtime-contract.ts";

export const PROTOCOL_VERSION = 1;
export const SIDECAR_VERSION = "1.0.0";
export const MIN_NODE_MAJOR = 24;
// Mirror of src/dual_engine/protocol.py: runtime tolerance floor is
// >=24.16.0 <25; the bundled Node pin is 24.24.0 (Rakazo ^24.24),
// see packaging/dual-engine-manifest.json. A dev machine below the
// pin (local v24.22.1) still runs, the gap is registered, not hidden.
export const MIN_NODE_VERSION: readonly [number, number, number] = [24, 16, 0];
export const MAX_NODE_VERSION_EXCLUSIVE: readonly [number, number, number] = [25, 0, 0];
export const PINNED_NODE_VERSION: readonly [number, number, number] = [24, 24, 0];
export const RPC_PATH = "/rpc";
export const MAX_BODY_BYTES = 1024 * 1024;
export const TIMESTAMP_WINDOW_MS = 30_000;
export const SIGNATURE_HEADER = "x-jarvis-signature";
const SIGNATURE_PREFIX = "v1=";

export type ErrorCode =
  | "CONTRACT_INVALID"
  | "CONTRACT_VERSION_MISMATCH"
  | "METHOD_UNKNOWN"
  | "AUTH_SIGNATURE_INVALID"
  | "AUTH_TIMESTAMP_SKEW"
  | "AUTH_REPLAY"
  | "AUTH_TOKEN_MISSING"
  | "NETWORK_NON_LOOPBACK"
  | "REQUEST_TOO_LARGE"
  | "REQUEST_TIMEOUT"
  | "REQUEST_CANCELLED"
  | "SIDECAR_UNAVAILABLE"
  | "SIDECAR_STARTUP_FAILED"
  | "SIDECAR_STARTUP_TIMEOUT"
  | "NODE_VERSION_UNSUPPORTED"
  | "INTERNAL";

export class RpcError extends Error {
  code: ErrorCode;
  status: number;
  retryable: boolean;

  constructor(
    code: ErrorCode,
    message: string,
    status: number,
    retryable: boolean = false,
  ) {
    super(message);
    this.code = code;
    this.status = status;
    this.retryable = retryable;
  }
}

// ---------------------------------------------------------------------------
// JSON schemas (mirrored in src/dual_engine/protocol.py)
// ---------------------------------------------------------------------------

export interface Schema {
  type?: string;
  const?: unknown;
  enum?: unknown[];
  required?: string[];
  properties?: Record<string, Schema>;
  additionalProperties?: boolean;
  items?: Schema;
  minItems?: number;
  maxItems?: number;
  minLength?: number;
  maxLength?: number;
  pattern?: string;
  minimum?: number;
  maximum?: number;
}

const EMPTY_PARAMS: Schema = {
  type: "object",
  properties: {},
  additionalProperties: false,
};


// Op-dispatch methods share one params/result shape: {space_id, op,
// payload} -> {outcome}. space_id may be empty only for
// computer.lifecycle/approval.face, whose guard then refuses with
// space_missing (backend-five3 negative semantics); the other op
// methods keep minLength 1.
function opMethod(spaceMinLength: number): { params: Schema; result: Schema } {
  return {
    params: {
      type: "object",
      required: ["space_id", "op", "payload"],
      properties: {
        space_id: { type: "string", minLength: spaceMinLength, maxLength: 128 },
        op: { type: "string", minLength: 1, maxLength: 64 },
        payload: { type: "object" },
      },
      additionalProperties: false,
    },
    result: {
      type: "object",
      required: ["outcome"],
      properties: { outcome: { type: "object" } },
      additionalProperties: false,
    },
  };
}

export const METHOD_SCHEMAS: Record<
  string,
  { params: Schema; result: Schema }
> = {
  handshake: {
    params: EMPTY_PARAMS,
    result: {
      type: "object",
      required: [
        "protocol",
        "sidecar_version",
        "node_version",
        "pid",
        "methods",
        "stateless",
        "uptime_ms",
      ],
      properties: {
        protocol: { const: PROTOCOL_VERSION },
        sidecar_version: { type: "string", pattern: "^\\d+\\.\\d+\\.\\d+$" },
        node_version: { type: "string", pattern: "^v\\d+\\.\\d+\\.\\d+$" },
        pid: { type: "integer", minimum: 1 },
        methods: {
          type: "array",
          items: { type: "string", minLength: 1 },
          minItems: 1,
        },
        stateless: { const: true },
        uptime_ms: { type: "integer", minimum: 0 },
      },
      additionalProperties: false,
    },
  },
  health: {
    params: EMPTY_PARAMS,
    result: {
      type: "object",
      required: ["status", "uptime_ms", "in_flight", "rss_bytes"],
      properties: {
        status: { enum: ["ok"] },
        uptime_ms: { type: "integer", minimum: 0 },
        in_flight: { type: "integer", minimum: 0 },
        rss_bytes: { type: "integer", minimum: 0 },
      },
      additionalProperties: false,
    },
  },
  "probe.echo": {
    params: {
      type: "object",
      required: ["message"],
      properties: {
        message: { type: "string", maxLength: 4096 },
        delay_ms: { type: "integer", minimum: 0, maximum: 10_000 },
      },
      additionalProperties: false,
    },
    result: {
      type: "object",
      required: ["message", "delay_ms"],
      properties: {
        message: { type: "string", maxLength: 4096 },
        delay_ms: { type: "integer", minimum: 0, maximum: 10_000 },
      },
      additionalProperties: false,
    },
  },
  "computer.recovery": opMethod(1),
  "computer.idle": opMethod(1),
  "security.sandbox_validate": opMethod(1),
  "security.tool_policy": opMethod(1),
  "computer.lease": opMethod(1),
  "approval.validate": opMethod(1),
  "routines.schedule": opMethod(1),
  "routines.natural": opMethod(1),
  "budget.policy": opMethod(1),
  "account.email": opMethod(1),
  "member.policy": opMethod(1),
  "message.pages": opMethod(1),
  "skill.draft": opMethod(1),
  "skill.package": opMethod(1),
  "workflow.definition": opMethod(1),
  "reminders.parse": opMethod(1),
  "bot.patrol": opMethod(1),
  "audit.reconcile": opMethod(1),
  "data.retention": opMethod(1),
  "knowledge.abstention": opMethod(1),
  "review.debate": opMethod(1),
  "license.assessment": opMethod(1),
  "version.change": opMethod(1),
  "intel.proposal": opMethod(1),
  "probation.gate": opMethod(1),
  "intel.capability": opMethod(1),
  "vendor.preset": opMethod(1),
  "forecast.series": opMethod(1),
  "stats.descriptive": opMethod(1),
  "artifacts.report": opMethod(1),
  "rate.judgement": opMethod(1),
  "evaluation.metrics": opMethod(1),
  "evaluation.agreement": opMethod(1),
  "ops.token_report": opMethod(1),
  "evaluation.report": opMethod(1),
  "fleet.status": opMethod(1),
  "radar.assessment": opMethod(1),
  "cost.anomaly": opMethod(1),
  "sizing.estimate": opMethod(1),
  "l10k.benchmark": opMethod(1),
  "planner.contract": opMethod(1),
  "key.limit": opMethod(1),
  "governance.dispatch": opMethod(1),
  "automation.gate": opMethod(1),
  "resource.steward": opMethod(1),
  "retention.policy": opMethod(1),
  "retention.planning": opMethod(1),
  "avatar.presentation": opMethod(1),
  "update.channel": opMethod(1),
  "update.policy": opMethod(1),
  "release.record": opMethod(1),
  "compat.matrix": opMethod(1),
  "support.ticket": opMethod(1),
  "plugin.migration": opMethod(1),
  "twa.status": opMethod(1),
  "voice.settings": opMethod(1),
  "goal.notify": opMethod(1),
  "push.ledger": opMethod(1),
  "ops.backend_d": opMethod(1),
  "ops.overview": opMethod(1),
  "ops.daily_summary": opMethod(1),
  "ops.balance_alerts": opMethod(1),
  "search.fusion": opMethod(1),
  "evidence.chain": opMethod(1),
  "dashboard.analytics": opMethod(1),
  "usage.grouping": opMethod(1),
  "ops.drilldown": opMethod(1),
  "ops.activity": opMethod(1),
  "ops.guard": opMethod(1),
  "ops.fleet": opMethod(1),
  "rss.status": opMethod(1),
  "connectivity.status": opMethod(1),
  "reasoning.params": opMethod(1),
  "model.pick": opMethod(1),
  "routing.quality": opMethod(1),
  "verification.verdict": opMethod(1),
  "roster.payload": opMethod(1),
  "local.model": opMethod(1),
  "status.render": opMethod(1),
  "health.judgement": opMethod(1),
  "benchmark.judgement": opMethod(1),
  "layout.ratios": opMethod(1),
  "knowledge.gate": opMethod(1),
  "verification.checklist": opMethod(1),
  "delegation.registry": opMethod(1),
  "golden.gate": opMethod(1),
  "alert.rule": opMethod(1),
  "deletion.proof": opMethod(1),
  "breach.window": opMethod(1),
  "selfupgrade.state": opMethod(1),
  "backup.retention": opMethod(1),
  "decision.twin": opMethod(1),
  "working.memory": opMethod(1),
  "golden.regression": opMethod(1),
  "model.discovery": opMethod(1),
  "upgrade.separation": opMethod(1),
  "upgrade.console_contract": opMethod(1),
  "selfmod.evidence": opMethod(1),
  "voice.subtitle_segments": opMethod(1),
  "export.safe_name": opMethod(1),
  "notify.shorten": opMethod(1),
  "briefing.speech": opMethod(1),
  "utf16.slice": opMethod(1),
  "assignment.select": opMethod(1),
  "orchestration.aggregate": opMethod(1),
  "skill.usage": opMethod(1),
  "skill.manifest": opMethod(1),
  "economy.billing": opMethod(1),
  "usage.report": opMethod(1),
  "forecast.presentation": opMethod(1),
  "metrics.scenario_defaults": opMethod(1),
  "metrics.anomaly_thresholds": opMethod(1),
  "metrics.task_dimensions": opMethod(1),
  "metrics.usage_spend": opMethod(1),
  "evaluation.aggregate": opMethod(1),
  "memory.sleep": opMethod(1),
  "death.diagnosis": opMethod(1),
  "teach.draft": opMethod(1),
  "log.cluster": opMethod(1),
  "contract.expiry": opMethod(1),
  "inbox.triage": opMethod(1),
  "ledger.judgement": opMethod(1),
  "documents.limits": opMethod(1),
  "mcp.presets": opMethod(1),
  "offline.status": opMethod(1),
  "chat.nav": opMethod(1),
  "owner.entries": opMethod(1),
  "plugins.list": opMethod(1),
  "meetings.link": opMethod(1),
  "projects.summary": opMethod(1),
  "connectapps.summary": opMethod(1),
  "employees.quality": opMethod(1),
  "team.summary": opMethod(1),
  "upstream.error": opMethod(1),
  "file.classify": opMethod(1),
  "model.failure": opMethod(1),
  "difficulty.classify": opMethod(1),
  "perception.judgement": opMethod(1),
  "rebuttal.judgement": opMethod(1),
  "routine.config": opMethod(1),
  "office.layout": opMethod(1),
  "registry.fields": opMethod(1),
  "scenario.validation": opMethod(1),
  "org.snapshot": opMethod(1),
  "seo.structure": opMethod(1),
  "org.template": opMethod(1),
  "skill.dependency": opMethod(1),
  "skill.record": opMethod(1),
  "skill.draft_review": opMethod(1),
  "knowledge.chunk": opMethod(1),
  "upgrade.file_manifest": opMethod(1),
  "markdown.structure": opMethod(1),
  "content.patrol": opMethod(1),
  "research.deep": opMethod(1),
  "cost.cli": opMethod(1),
  "org.cli": opMethod(1),
  "solution.cli": opMethod(1),
  "reminders.cli": opMethod(1),
  "plan.steps": opMethod(1),
  "radar.ingest": opMethod(1),
  "evaluation.llm_eval": opMethod(1),
  "code.graph": opMethod(1),
  "briefing.morning": opMethod(1),
  "brief.daily": opMethod(1),
  "chaos.drill": opMethod(1),
  "cost.metering": opMethod(1),
  "suggest.c": opMethod(1),
  "github.digest": opMethod(1),
  "shell.cli": opMethod(1),
  "media.image": opMethod(1),
  "media.video": opMethod(1),
  "pdf.render": opMethod(1),
  "llm.json": opMethod(1),
  "barcode.decode": opMethod(1),
  "intel.budget": opMethod(1),
  "system.jobs": opMethod(1),
  "intel.weekly": opMethod(1),
  "cost.anomaly_job": opMethod(1),
  "scheduler.tick_trigger": opMethod(1),
  "voice.translate": opMethod(1),
  "ocr.judgement": opMethod(1),
  "voice.diarization": opMethod(1),
  "voice.audio_decode": opMethod(1),
  "voice.tts": opMethod(1),
  "session.lifecycle": opMethod(1),
  "brand.judgement": opMethod(1),
  "skill.frontmatter": opMethod(1),
  "name.clean": opMethod(1),
  "datetime.tool": opMethod(1),
  "knowledge.filetype": opMethod(1),
  "memory.tool": opMethod(1),
  "file.tool": opMethod(1),
  "code.runner": opMethod(1),
  "research.tool": opMethod(1),
  "media.tool": opMethod(1),
  "plugin.tool": opMethod(1),
  "deep_research.tool": opMethod(1),
  "builtin.wrapper": opMethod(1),
  "byte.format": opMethod(1),
  "csv.guard": opMethod(1),
  "pkce.verifier": opMethod(1),
  "date.shape": opMethod(1),
  "multipart.form": opMethod(1),
  "canary.gate": opMethod(1),
  "capacity.budget": opMethod(1),
  "disk.full": opMethod(1),
  "semver.judgement": opMethod(1),
  "dr.readiness": opMethod(1),
  "causal.world": opMethod(1),
  "office.scheduling": opMethod(1),
  "office.meeting": opMethod(1),
  "office.doc_comments": opMethod(1),
  "life.study": opMethod(1),
  "data.anomaly": opMethod(1),
  "data.report": opMethod(1),
  "topo.sort": opMethod(1),
  "edge.readiness": opMethod(1),
  "collab.edit": opMethod(1),
  "adapter.catalog": opMethod(1),
  "connections.status": opMethod(1),
  "computer.status": opMethod(1),
  "skill.library": opMethod(1),
  "data.market_intel": opMethod(1),
  "security.phishing": opMethod(1),
  "backup.path_rewrite": opMethod(1),
  "memory.cli": opMethod(1),
  "voice.simultaneous": opMethod(1),
  "support.draft": opMethod(1),
  "email.rules": opMethod(1),
  "opinion.monitor": opMethod(1),
  "contract.review": opMethod(1),
  "social.queue": opMethod(1),
  "music.playlists": opMethod(1),
  "agent.cli": opMethod(1),
  "skill.binding": opMethod(1),
  "rss.subscription": opMethod(1),
  "correction.rules": opMethod(1),
  "health.remind": opMethod(1),
  "supplier.compare": opMethod(1),
  "intel.report": opMethod(1),
  "model.registry": opMethod(1),
  "ai.distill_retrieval": opMethod(1),
  "reasoning.chain_of_thought": opMethod(1),
  "reasoning.deductive": opMethod(1),
  "media.image_format": opMethod(1),
  "desktop.firewall": opMethod(1),
  "desktop.about": opMethod(1),
  "music.metadata": opMethod(1),
  "music.midi": opMethod(1),
  "ops.ingest_job": opMethod(1),
  "ops.event_json_safe": opMethod(1),
  "ops.signal_coalesce": opMethod(1),
  "ops.kernels_registry_lookup": opMethod(1),
  "ops.kernels_init_shutdown": opMethod(1),
  "ops.kernels_transition": opMethod(1),
  "ops.kernels_drive_all": opMethod(1),
  "ops.kernels_snapshot": opMethod(1),
  "ops.kernels_lifecycle": opMethod(1),
  "ops.alerts_list": opMethod(1),
  "ops.owner_summary": opMethod(1),
  "data.competitor_watch": opMethod(1),
  "office.invoice_fields": opMethod(1),
  "intel.recommend_intent": opMethod(1),
  "intel.evaluate_plan": opMethod(1),
  "context.budget": opMethod(1),
  "intel.decision": opMethod(1),
  "ratio.value": opMethod(1),
  "duration.value": opMethod(1),
  "pitch.value": opMethod(1),
  "timbre.value": opMethod(1),
  "rate.value": opMethod(1),
  "delivery.value": opMethod(1),
  "callback.value": opMethod(1),
  "price.value": opMethod(1),
  "speech.value": opMethod(1),
  "voice.value": opMethod(1),
  "budget.value": opMethod(1),
  "cost.value": opMethod(1),
  "checkpoint.value": opMethod(1),
  "usage.value": opMethod(1),
  "remote.value": opMethod(1),
  "circuit.value": opMethod(1),
  "warning.value": opMethod(1),
  "volume.value": opMethod(1),
  "bool.value": opMethod(1),
  "count.value": opMethod(1),
  "size.value": opMethod(1),
  "money.amount": opMethod(1),
  "list.pagination": opMethod(1),
  "security.expiry": opMethod(1),
  "pool.bounds": opMethod(1),
  "error.detail": opMethod(1),
  "security.acl": opMethod(1),
  "security.totp": opMethod(1),
  "tech.api_debug": opMethod(1),
  "tech.db_guard": opMethod(1),
  "money.time": opMethod(1),
  "space.legacy_claim": opMethod(1),
  "security.upload_scan": opMethod(1),
  "calendar.store": opMethod(1),
  "office.esign": opMethod(1),
  "life.household": opMethod(1),
  "life.shopping": opMethod(1),
  "life.trips": opMethod(1),
  "cost_routing.grade": opMethod(1),
  "avatar_id.validate": opMethod(1),
  "desktop.no_window_flags": opMethod(1),
  "listeners.remove": opMethod(1),
  "alerts.sinks": opMethod(1),
  "gateway.stop_log": opMethod(1),
  "window.icon": opMethod(1),
  "tray.icons": opMethod(1),
  "upgrade.version": opMethod(1),
  "html.text": opMethod(1),
  "link.header": opMethod(1),
  "web.extract": opMethod(1),
  "center.status": opMethod(1),
  "iso.time": opMethod(1),
  "artifacts.cli": opMethod(1),
  "search.tokens": opMethod(1),
  "intel.correction": opMethod(1),
  "build.info": opMethod(1),
  "dependency.probe": opMethod(1),
  "sqlite.no_mmap": opMethod(1),
  "process.pid_probe": opMethod(1),
  "system.metrics": opMethod(1),
  "hooks.dead_letter": opMethod(1),
  "stats.percentile": opMethod(1),
  "batch.chunked": opMethod(1),
  "window.sliding": opMethod(1),
  "archive.dated": opMethod(1),
  "text.decode": opMethod(1),
  "life.care": opMethod(1),
  "voice.turns": opMethod(1),
  "office.business_card": opMethod(1),
  "survey.analysis": opMethod(1),
  "feature.flags": opMethod(1),
  "text.table": opMethod(1),
  "upload.resumable": opMethod(1),
  "media.image_batch": opMethod(1),
  "intel.graph_summary": opMethod(1),
  "activity.rows": opMethod(1),
  "team.reconcile": opMethod(1),
  "voice.vad": opMethod(1),
  "voice.stt": opMethod(1),
  "task.priority": opMethod(1),
  "reminder.settings": opMethod(1),
  "scheduler.daily_run": opMethod(1),
  "scheduler.interval_chain": opMethod(1),
  // Runtime contract only (agent.step unwired, fail-closed in
  // dispatchRuntime); schema defined once in runtime-contract.ts.
  "runtime.agent": RUNTIME_METHOD_SCHEMA,
  "computer.lifecycle": opMethod(0),
  "approval.face": opMethod(0),
  "system.idle_sweep": {
    // System op: no Space of its own (sweeps every Space's idle leases;
    // decision in computer-lease.ts lease_idle_sweep). Signed envelope
    // carries no space_id; params must not claim one either.
    params: {
      type: "object",
      required: ["payload"],
      properties: {
        payload: { type: "object" },
      },
      additionalProperties: false,
    },
    result: {
      type: "object",
      required: ["outcome"],
      properties: { outcome: { type: "object" } },
      additionalProperties: false,
    },
  },
  "system.lease_pure": {
    // Pure lease helpers (damage/abandoned) with no Space; op whitelist
    // enforced in server dispatch.
    params: {
      type: "object",
      required: ["op", "payload"],
      properties: {
        op: { type: "string", minLength: 1, maxLength: 64 },
        payload: { type: "object" },
      },
      additionalProperties: false,
    },
    result: {
      type: "object",
      required: ["outcome"],
      properties: { outcome: { type: "object" } },
      additionalProperties: false,
    },
  },
  // Stateless job execution absorbed from the governance B-15 job
  // contract (takeover shard D): immutable envelope, capability
  // allowlist (js.syntax_check), no state written. space_id optional
  // passthrough; a claimed Space must be carried in the signed
  // envelope and match it (enforced in server dispatch, same guard
  // as the payload-space ops).
  "job.execute": {
    params: {
      type: "object",
      required: ["bot_id", "task_id", "session_id", "idempotency_key",
        "capability", "deadline_ms"],
      properties: {
        bot_id: { type: "string", minLength: 1, maxLength: 128 },
        task_id: { type: "string", minLength: 1, maxLength: 128 },
        session_id: { type: "string", minLength: 1, maxLength: 128 },
        idempotency_key: { type: "string", minLength: 1, maxLength: 128 },
        capability: { type: "string", minLength: 1, maxLength: 64 },
        deadline_ms: { type: "number", minimum: 0 },
        space_id: { type: "string", minLength: 1, maxLength: 128 },
        payload: { type: "object" },
      },
      additionalProperties: false,
    },
    result: {
      type: "object",
      required: ["task_id", "idempotency_key", "capability", "output",
        "elapsed_ms", "state_written"],
      properties: {
        task_id: { type: "string", minLength: 1 },
        idempotency_key: { type: "string", minLength: 1 },
        capability: { type: "string", minLength: 1 },
        output: { type: "object" },
        elapsed_ms: { type: "integer", minimum: 0 },
        state_written: { const: false },
      },
      additionalProperties: false,
    },
  },
  shutdown: {
    params: EMPTY_PARAMS,
    result: {
      type: "object",
      required: ["status"],
      properties: { status: { enum: ["shutting_down"] } },
      additionalProperties: false,
    },
  },
};


// State-write methods do not exist in this contract (B-15 anti
// double-write): task/session/approval truth lives only in Python.
// Receiving one is a double-write attempt and fails closed with an
// explicit message, never a silent unknown-method shrug. Mirrored
// in src/dual_engine/protocol.py (parity test locks the set).
export const FORBIDDEN_STATE_WRITE_METHODS: ReadonlySet<string> = new Set([
  "state.write", "task.create", "task.update", "task.delete",
  "session.create", "session.update", "session.delete",
  "approval.decide", "approval.create",
]);

export const REQUEST_ENVELOPE_SCHEMA: Schema = {
  type: "object",
  required: ["protocol", "id", "method", "params", "timestamp_ms", "nonce"],
  properties: {
    protocol: { const: PROTOCOL_VERSION },
    id: { type: "string", minLength: 1, maxLength: 128 },
    method: { type: "string", minLength: 1, maxLength: 128 },
    params: { type: "object" },
    timestamp_ms: { type: "integer", minimum: 0 },
    nonce: { type: "string", minLength: 16, maxLength: 128 },
    space_id: { type: "string", minLength: 1, maxLength: 128 },
  },
  additionalProperties: false,
};

function typeMatches(expected: string, value: unknown): boolean {
  switch (expected) {
    case "object":
      return typeof value === "object" && value !== null && !Array.isArray(value);
    case "array":
      return Array.isArray(value);
    case "string":
      return typeof value === "string";
    case "boolean":
      return typeof value === "boolean";
    case "integer":
      return typeof value === "number" && Number.isInteger(value);
    case "number":
      return typeof value === "number" && Number.isFinite(value);
    case "null":
      return value === null;
    default:
      return false;
  }
}

export function validate(schema: Schema, value: unknown, path: string = "$"): void {
  const fail = (reason: string): never => {
    throw new RpcError("CONTRACT_INVALID", `${path}: ${reason}`, 400);
  };
  if (schema.const !== undefined && value !== schema.const) {
    fail(`must equal ${JSON.stringify(schema.const)}`);
  }
  if (schema.enum !== undefined && !schema.enum.includes(value)) {
    fail(`must be one of ${JSON.stringify(schema.enum)}`);
  }
  if (schema.type !== undefined && !typeMatches(schema.type, value)) {
    fail(`must be of type ${schema.type}`);
  }
  if (typeMatches("object", value)) {
    const obj = value as Record<string, unknown>;
    // Own-property checks throughout: `in` walks the prototype
    // chain, so unknown fields named constructor/__proto__ passed
    // additionalProperties:false (Python jsonschema rejects them).
    for (const key of schema.required ?? []) {
      if (!Object.hasOwn(obj, key)) fail(`missing required field '${key}'`);
    }
    const properties = schema.properties ?? {};
    if (schema.additionalProperties === false) {
      for (const key of Object.keys(obj)) {
        if (!Object.hasOwn(properties, key)) {
          fail(`unknown field '${key}'`);
        }
      }
    }
    for (const [key, subschema] of Object.entries(properties)) {
      if (Object.hasOwn(obj, key)) {
        validate(subschema, obj[key], `${path}.${key}`);
      }
    }
  }
  if (Array.isArray(value)) {
    if (schema.minItems !== undefined && value.length < schema.minItems) {
      fail("too few items");
    }
    if (schema.maxItems !== undefined && value.length > schema.maxItems) {
      fail("too many items");
    }
    if (schema.items !== undefined) {
      value.forEach((item, index) =>
        validate(schema.items as Schema, item, `${path}[${index}]`),
      );
    }
  }
  if (typeof value === "string") {
    if (schema.minLength !== undefined && value.length < schema.minLength) {
      fail("string too short");
    }
    if (schema.maxLength !== undefined && value.length > schema.maxLength) {
      fail("string too long");
    }
    if (schema.pattern !== undefined && !new RegExp(schema.pattern).test(value)) {
      fail("string does not match required pattern");
    }
  }
  if (typeof value === "number") {
    if (schema.minimum !== undefined && value < schema.minimum) {
      fail("number below minimum");
    }
    if (schema.maximum !== undefined && value > schema.maximum) {
      fail("number above maximum");
    }
  }
}

// ---------------------------------------------------------------------------
// Signing
// ---------------------------------------------------------------------------

function hmacHex(token: string, message: string): string {
  return createHmac("sha256", token).update(message, "utf8").digest("hex");
}

function bodyDigest(body: Buffer): string {
  return createHash("sha256").update(body).digest("hex");
}

export function verifyRequestSignature(
  token: string,
  body: Buffer,
  timestampMs: number,
  nonce: string,
  headerValue: string | undefined,
): boolean {
  if (!headerValue) return false;
  const message = `POST\n${RPC_PATH}\n${timestampMs}\n${nonce}\n${bodyDigest(body)}`;
  const expected = Buffer.from(SIGNATURE_PREFIX + hmacHex(token, message), "utf8");
  const actual = Buffer.from(headerValue.trim(), "utf8");
  return expected.length === actual.length && timingSafeEqual(expected, actual);
}

export function signResponse(
  token: string,
  requestId: string,
  body: Buffer,
): string {
  const message = `RESPONSE\n${requestId}\n${bodyDigest(body)}`;
  return SIGNATURE_PREFIX + hmacHex(token, message);
}

// ---------------------------------------------------------------------------
// Environment fences
// ---------------------------------------------------------------------------

export function isLoopbackAddress(address: string | undefined): boolean {
  if (!address) return false;
  const normalized = address.startsWith("::ffff:")
    ? address.slice("::ffff:".length)
    : address;
  return normalized === "::1" || /^127\.\d{1,3}\.\d{1,3}\.\d{1,3}$/.test(normalized);
}

export function nodeMajor(version: string): number {
  const match = /^v(\d+)\.\d+\.\d+$/.exec(version.trim());
  return match ? Number(match[1]) : 0;
}

export function parseNodeVersion(
  version: string,
): [number, number, number] | null {
  const match = /^v(\d+)\.(\d+)\.(\d+)$/.exec(version.trim());
  return match
    ? [Number(match[1]), Number(match[2]), Number(match[3])]
    : null;
}

export function isSupportedNodeVersion(version: string): boolean {
  const parsed = parseNodeVersion(version);
  if (!parsed) return false;
  const cmp = (a: readonly number[], b: readonly number[]): number =>
    a[0] - b[0] || a[1] - b[1] || a[2] - b[2];
  return (
    cmp(parsed, MIN_NODE_VERSION) >= 0 &&
    cmp(parsed, MAX_NODE_VERSION_EXCLUSIVE) < 0
  );
}
