// Backend-D five-item status core: the honest tier
// judgement for the settings ops surface (document
// generation, voice, retention/deletion, cost anomaly,
// chaos drill) as deterministic verdicts -- tier, count,
// count label, detail branch code and aggregate tier
// counts. This core stores nothing and reads nothing --
// Python keeps the probes (installed-library checks,
// voice pipeline status, retention settings, balance
// alerts, cost scan, ops ledger), the labels, sources
// and every user-facing detail string as single truth,
// and passes typed facts only: presence/ready booleans,
// category day values, alert/anomaly/unknown counts,
// the cost scan system tier string and drill pass/total
// counts. Bot names, settings values beyond category
// days, file paths and credentials never cross IPC.
//
// Upstream provenance: validator judgement form after
// Paperclip (MIT, commit 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77)
// packages/shared/src/validators/*. Directory-level licence:
// packages/shared/package.json declares "license": "MIT",
// covered by the repository root LICENSE (MIT); no upstream
// root NOTICE, and no enterprise/ee/AGPL/BSL/SSPL paths. See
// sidecar/NOTICE.md and compliance/DUAL-ENGINE-SBOM.json.
//
// JARVIS adaptations, registered not hidden (carried over
// from the deleted Python judgement in
// src/ai/ops_console.py backend_d_status and its probes):
// - The five-item rules are JARVIS's own judgement, moved
//   here verbatim so the verdict has ONE authority; the
//   Python copy is deleted. Quirks preserved: a probe
//   failure is the error tier with count null (never a
//   fabricated 0); retention counts a category only when
//   its day value is positive and is not_configured while
//   automatic cleanup is disabled however many categories
//   are set; cost anomaly is not_configured only when no
//   service is monitored AND the scan tier is
//   not_configured, and any alerting service, anomaly,
//   unknown-price row or degraded scan degrades it; a
//   chaos drill that never ran is not_run, ready only
//   when total is non-zero and every scenario passed;
//   detail part selection order is balance, anomalies (or
//   no-anomaly when bots were scanned), unknown-price.
// - Space guard layer + JSON dispatch are the JARVIS seam:
//   the signed envelope Space must match the params Space
//   (enforced in server.ts), and a payload claiming a Space
//   must claim the envelope Space. Calls travel under the
//   global_legacy bucket, which grants nothing (the status
//   is for the local owner). Sidecar unavailable fails
//   closed in Python: the call raises, no status verdict
//   is fabricated.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export const GLOBAL_SPACE = "global_legacy";

export class BackendDStatusCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;

  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "BackendDStatusCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new BackendDStatusCoreError(reason, message, params);
}

type Obj = Record<string, unknown>;

function asObj(value: unknown): Obj {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? (value as Obj)
    : {};
}

function boolList(value: unknown): boolean[] {
  return Array.isArray(value) ? value.map((v) => v === true) : [];
}

function num(value: unknown): number {
  return typeof value === "number" && Number.isFinite(value) ? value : 0;
}

interface Verdict {
  id: string;
  tier: string;
  count: number | null;
  count_label: string;
  detail_code: string;
  show_missing: boolean;
  parts: string[];
}

function verdict(
  id: string,
  tier: string,
  count: number | null,
  countLabel: string,
  detailCode: string,
  showMissing = false,
  parts: string[] = [],
): Verdict {
  return {
    id,
    tier,
    count,
    count_label: countLabel,
    detail_code: detailCode,
    show_missing: showMissing,
    parts,
  };
}

function errorVerdict(id: string): Verdict {
  return verdict(id, "error", null, "", "probe_error");
}

function partsTier(id: string, flags: boolean[], total: number,
                   countLabel: string, readyCode: string,
                   noneCode: string): Verdict {
  const ready = flags.filter(Boolean).length;
  const tier = ready === total ? "ready" : ready ? "degraded" : "unavailable";
  return verdict(
    id, tier, ready, countLabel,
    ready ? readyCode : noneCode, ready !== total,
  );
}

function retentionVerdict(facts: Obj): Verdict {
  const values = Array.isArray(facts.category_values)
    ? facts.category_values.map(num)
    : [];
  const categories = values.filter((v) => v > 0).length;
  if (facts.enabled !== true) {
    return verdict(
      "retention_deletion", "not_configured", categories,
      " 类已设保留期", "retention_disabled",
    );
  }
  return verdict(
    "retention_deletion", categories === 4 ? "ready" : "degraded",
    categories, "/4 类已设保留期", "retention_enabled",
  );
}

function costVerdict(facts: Obj): Verdict {
  const alerting = num(facts.alerting);
  const total = num(facts.total);
  const anomalies = num(facts.anomalies);
  const unknown = num(facts.unknown);
  const scanTier = typeof facts.scan_tier === "string" ? facts.scan_tier : "";
  const scanBots = num(facts.scan_bots);
  if (total === 0 && scanTier === "not_configured") {
    return verdict(
      "cost_anomaly", "not_configured", 0, " 个服务在监控",
      "cost_not_configured",
    );
  }
  const tier =
    alerting || anomalies || unknown || scanTier === "degraded"
      ? "degraded"
      : "ready";
  const parts: string[] = [];
  if (total) parts.push("balance");
  if (anomalies) parts.push("anomalies");
  else if (scanBots) parts.push("no_anomaly");
  if (unknown) parts.push("unknown");
  return verdict(
    "cost_anomaly", tier, alerting + anomalies, " 项告警",
    parts.length ? "cost_parts" : "cost_monitoring", false, parts,
  );
}

function chaosVerdict(facts: Obj): Verdict {
  if (facts.has_last !== true) {
    return verdict(
      "chaos_drill", "not_run", 0, " 次演练记录", "chaos_not_run",
    );
  }
  const passed = num(facts.passed);
  const total = num(facts.total);
  const tier = total && passed === total ? "ready" : "degraded";
  return verdict(
    "chaos_drill", tier, passed, `/${total} 项通过`, "chaos_last",
  );
}

const TIERS = [
  "ready", "degraded", "unavailable",
  "not_configured", "not_run", "error",
];

function status(params: Obj): Record<string, unknown> {
  const doc = asObj(params.document_generation);
  const voice = asObj(params.voice);
  const retention = asObj(params.retention_deletion);
  const cost = asObj(params.cost_anomaly);
  const chaos = asObj(params.chaos_drill);
  const items: Verdict[] = [
    doc.probe_error === true
      ? errorVerdict("document_generation")
      : typeof doc.custom_tier === "string"
        ? verdict("document_generation", doc.custom_tier, null, "", "custom")
        : partsTier("document_generation", boolList(doc.present), 4,
                    "/4 种格式", "doc_present", "doc_none"),
    voice.probe_error === true
      ? errorVerdict("voice")
      : typeof voice.custom_tier === "string"
        ? verdict("voice", voice.custom_tier, null, "", "custom")
        : partsTier("voice", boolList(voice.ready), 3,
                    "/3 路", "voice_ready", "voice_none"),
    retention.probe_error === true
      ? errorVerdict("retention_deletion")
      : typeof retention.custom_tier === "string"
        ? verdict("retention_deletion", retention.custom_tier, null, "",
                  "custom")
        : retentionVerdict(retention),
    cost.probe_error === true
      ? errorVerdict("cost_anomaly")
      : typeof cost.custom_tier === "string"
        ? verdict("cost_anomaly", cost.custom_tier, null, "", "custom")
        : costVerdict(cost),
    chaos.probe_error === true
      ? errorVerdict("chaos_drill")
      : typeof chaos.custom_tier === "string"
        ? verdict("chaos_drill", chaos.custom_tier, null, "", "custom")
        : chaosVerdict(chaos),
  ];
  const counts: Record<string, number> = { total: items.length };
  for (const tier of TIERS) {
    counts[tier] = items.filter((i) => i.tier === tier).length;
  }
  return { items, counts };
}

export interface BackendDStatusRequest {
  space_id: string;
  method: string;
  params: Record<string, unknown>;
}

function guardSpace(envelopeSpace: string, claimed: unknown): void {
  const space = typeof claimed === "string" ? claimed.trim() : "";
  if (!space) return;
  if (space !== envelopeSpace) {
    fail(
      "space_mismatch",
      "payload space does not match the signed envelope space",
    );
  }
}

export function dispatchBackendDStatus(
  request: BackendDStatusRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.backend_d_status_space_id);
  switch (request.method) {
    case "status":
      return status(params);
    default:
      return fail(
        "unknown_method",
        `unknown backend-d status method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as BackendDStatusRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchBackendDStatus(request),
      }),
    );
  } catch (error) {
    const err = error as Error & {
      reason?: string;
      params?: Record<string, unknown>;
    };
    process.stdout.write(
      JSON.stringify({
        ok: false,
        error: {
          name: err.name,
          message: err.message,
          reason: err.reason,
          params: err.params,
        },
      }),
    );
    process.exitCode = 1;
  }
}
