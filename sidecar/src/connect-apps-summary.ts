// Connect-apps summary judgement core: the
// connect-apps read-face judgement (nine-status
// zero-filled counts with unknown statuses
// appended in first-seen order, total accounts,
// needs-attention subset, exception-centre
// attention/open-incident selection, Activepieces
// revoked-filtered connected-over-probe status
// with latest-updated fallback, status labels,
// verified/can-connect, statuses/labels/tool
// policy catalogue) as a deterministic plan.
// This core stores nothing and reads nothing --
// Python keeps the account/incident stores as
// single truth and passes typed facts only:
// status strings, incident status + visibility
// booleans, updated_at numeric facts and the
// runtime probe boolean. Account ids, labels,
// owners, Space ids, credential references and
// incident bodies never cross IPC; Python
// refills rows locally by index.
//
// Upstream provenance: validator judgement form
// after Paperclip (MIT, commit
// 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77)
// packages/shared/src/validators/*. Directory-
// level licence: packages/shared/package.json
// declares "license": "MIT", covered by the
// repository root LICENSE (MIT); no upstream
// root NOTICE, and no enterprise/ee/AGPL/BSL/
// SSPL code in these paths. See
// sidecar/NOTICE.md and
// compliance/DUAL-ENGINE-SBOM.json.
//
// JARVIS adaptations, registered not hidden
// (carried over from the deleted Python
// judgement in src/integrations/connect_apps.py
// status_counts/exception_center and
// src/gateway/connect_apps.py summary/
// activepieces status): the rules are JARVIS's
// own judgement, moved here verbatim so
// connect-apps summary selection has ONE
// authority; the Python copy is deleted.
// Credential/authorization judgement is NOT
// moved: connect, authorize and credential
// paths stay Python. Sidecar unavailable fails
// closed in Python: no connection verdict is
// fabricated.
//
// Space guard layer + JSON dispatch are the
// JARVIS seam: summaries are read under the
// account gate the gateway owns and travel
// under the global_legacy envelope; a payload
// claiming a Space must claim the envelope
// Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class ConnectAppsSummaryCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;

  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "ConnectAppsSummaryCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new ConnectAppsSummaryCoreError(reason, message, params);
}

type Obj = Record<string, unknown>;

function asObj(value: unknown): Obj {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? (value as Obj)
    : {};
}

const STATUSES = [
  "not_connected",
  "pending_authorization",
  "saved_unverified",
  "connected",
  "degraded",
  "expired",
  "invalid",
  "revoked",
  "disabled",
];

const LABELS: Record<string, string> = {
  not_connected: "未连接",
  pending_authorization: "待授权",
  saved_unverified: "已保存待验证",
  connected: "已连接（已验证）",
  degraded: "异常降级",
  expired: "已过期",
  invalid: "凭证无效",
  revoked: "已撤销",
  disabled: "已停用",
};

const ATTENTION = [
  "degraded",
  "expired",
  "invalid",
  "pending_authorization",
];

const TOOL_POLICIES = ["allow", "ask_each_time", "read_only", "deny"];

interface StatusFact {
  kind: string;
  value: unknown;
}

function statusFact(value: unknown): StatusFact {
  const fact = asObj(value);
  return {
    kind: typeof fact.kind === "string" ? fact.kind : "other",
    value: fact.value ?? null,
  };
}

function isStatus(fact: StatusFact, name: string): boolean {
  return fact.kind === "str" && fact.value === name;
}

function statusFacts(params: Obj): StatusFact[] {
  const raw = Array.isArray(params.statuses) ? params.statuses : [];
  return raw.map(statusFact);
}

interface CountEntry {
  kind: string;
  value: unknown;
  count: number;
}

function countEntries(facts: StatusFact[]): CountEntry[] {
  const entries: CountEntry[] = STATUSES.map((status) => ({
    kind: "str",
    value: status,
    count: 0,
  }));
  for (const fact of facts) {
    const found = entries.find(
      (entry) => entry.kind === fact.kind && entry.value === fact.value,
    );
    if (found) found.count += 1;
    else entries.push({ kind: fact.kind, value: fact.value, count: 1 });
  }
  return entries;
}

function countsObject(entries: CountEntry[]): Record<string, number> {
  const out: Record<string, number> = {};
  for (const entry of entries) {
    const key =
      entry.kind === "str" ? String(entry.value) : String(entry.value);
    out[key] = entry.count;
  }
  return out;
}

function needsAttention(entries: CountEntry[]): number {
  let total = 0;
  for (const name of ATTENTION) {
    const entry = entries.find(
      (item) => item.kind === "str" && item.value === name,
    );
    total += entry ? entry.count : 0;
  }
  return total;
}

function summaryPlan(params: Obj): Record<string, unknown> {
  const facts = statusFacts(params);
  const entries = countEntries(facts);
  return {
    status_counts: countsObject(entries),
    count_entries: entries,
    statuses: [...STATUSES],
    status_labels: { ...LABELS },
    tool_policies: [...TOOL_POLICIES],
    total_accounts: facts.length,
    needs_attention: needsAttention(entries),
  };
}

function exceptionsPlan(params: Obj): Record<string, unknown> {
  const facts = statusFacts(params);
  const entries = countEntries(facts);
  const attentionIndices: number[] = [];
  facts.forEach((fact, index) => {
    if (ATTENTION.some((name) => isStatus(fact, name))) {
      attentionIndices.push(index);
    }
  });
  const incidents = Array.isArray(params.incidents)
    ? params.incidents
    : [];
  const openIndices: number[] = [];
  incidents.forEach((raw, index) => {
    const incident = asObj(raw);
    const status = statusFact(incident.status);
    if (
      incident.visible === true &&
      (isStatus(status, "open") || isStatus(status, "acknowledged"))
    ) {
      openIndices.push(index);
    }
  });
  return {
    attention_indices: attentionIndices,
    open_incident_indices: openIndices,
    status_counts: countsObject(entries),
    count_entries: entries,
    needs_attention: attentionIndices.length,
    open_incident_count: openIndices.length,
  };
}

interface StampFact {
  kind: string;
  pyType: string;
  value: unknown;
}

function stampFact(value: unknown): StampFact {
  const fact = asObj(value);
  return {
    kind: typeof fact.kind === "string" ? fact.kind : "other",
    pyType: typeof fact.py_type === "string" ? fact.py_type : "object",
    value: fact.value ?? null,
  };
}

function numericValue(fact: StampFact): number | null {
  if (fact.kind === "bool") return fact.value === true ? 1 : 0;
  if (fact.kind !== "number") return null;
  if (fact.value === "NaN") return NaN;
  if (fact.value === "Infinity") return Infinity;
  if (fact.value === "-Infinity") return -Infinity;
  return typeof fact.value === "number" ? fact.value : NaN;
}

function compareCodePoints(a: string, b: string): number {
  const left = Array.from(a);
  const right = Array.from(b);
  const shared = Math.min(left.length, right.length);
  for (let index = 0; index < shared; index += 1) {
    const diff =
      (left[index].codePointAt(0) ?? 0) -
      (right[index].codePointAt(0) ?? 0);
    if (diff !== 0) return diff;
  }
  return left.length - right.length;
}

// Python max() candidate > best semantics, incl.
// NaN comparisons being false and mixed-type
// TypeError wording.
function stampGreater(candidate: StampFact, best: StampFact): boolean {
  const left = numericValue(candidate);
  const right = numericValue(best);
  if (left !== null && right !== null) return left > right;
  if (candidate.kind === "str" && best.kind === "str") {
    return (
      compareCodePoints(String(candidate.value), String(best.value)) > 0
    );
  }
  return fail(
    "python_error_TypeError",
    `'>' not supported between instances of ` +
      `'${candidate.pyType}' and '${best.pyType}'`,
    { error_type: "TypeError" },
  );
}

function activepiecesPlan(params: Obj): Record<string, unknown> {
  const raw = Array.isArray(params.accounts) ? params.accounts : [];
  const accounts = raw.map((item) => {
    const account = asObj(item);
    return {
      status: statusFact(account.status),
      updatedAt: stampFact(account.updated_at),
    };
  });
  const visible = accounts.filter(
    (account) => !isStatus(account.status, "revoked"),
  );
  let status: StatusFact;
  if (visible.some((account) => isStatus(account.status, "connected"))) {
    status = {
      kind: "str",
      value: params.probe_ok === true ? "connected" : "degraded",
    };
  } else if (visible.length > 0) {
    let best = visible[0];
    for (const candidate of visible.slice(1)) {
      if (stampGreater(candidate.updatedAt, best.updatedAt)) {
        best = candidate;
      }
    }
    status = best.status;
  } else {
    status = { kind: "str", value: "not_connected" };
  }
  const statusValue =
    status.kind === "str" ? (status.value as string) : status.value;
  const label =
    status.kind === "str" &&
    Object.prototype.hasOwnProperty.call(LABELS, status.value as string)
      ? LABELS[status.value as string]
      : statusValue;
  const connected = isStatus(status, "connected");
  return {
    status: statusValue,
    status_kind: status.kind,
    status_label: label,
    verified: connected,
    can_connect: !connected,
  };
}

export interface ConnectAppsSummaryRequest {
  space_id: string;
  method: string;
  params: Record<string, unknown>;
}

function guardSpace(envelopeSpace: string, claimed: unknown): void {
  if (claimed === undefined || claimed === null || claimed === "") return;
  if (String(claimed).trim() !== envelopeSpace) {
    fail(
      "space_mismatch",
      "payload space does not match the signed envelope space",
    );
  }
}

export function dispatchConnectAppsSummary(
  request: ConnectAppsSummaryRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.connect_apps_space_id);
  switch (request.method) {
    case "summary":
      return summaryPlan(params);
    case "exceptions":
      return exceptionsPlan(params);
    case "activepieces":
      return activepiecesPlan(params);
    default:
      return fail(
        "unknown_method",
        `unknown connect apps summary method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as ConnectAppsSummaryRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchConnectAppsSummary(request),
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
