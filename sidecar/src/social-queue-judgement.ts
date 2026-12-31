// Social queue judgement core: the deterministic
// verdicts behind src/ai/social_queue.py -- the
// Space-required gate, platform allowlist and
// body non-empty gates, scheduled-time ISO/tz
// gates and the 5000-char truncation length,
// ledger corruption classification, list/due row
// inclusion, the request-publish status gate and
// the cancel transition gate, all in the old
// check order. The former Python judgement is
// deleted; this core is the ONE authority. It
// stores nothing and reads nothing -- Python
// probes staged in the old order, extracting
// typed facts only: stripped-text lengths,
// platform and status codes, parse/tz booleans,
// row match booleans, due delta microseconds and
// ledger shape codes. Space, platform, body,
// draft id, status and scheduled-time text never
// cross IPC and are refilled locally; file IO,
// uuid and clock stay Python executor work.
// Publishing itself is not judged here:
// request-publish only produces the approval
// payload, as before. A core outage fails
// closed: no verdict is fabricated.
//
// Provenance: validator judgement form after
// Paperclip (MIT, commit
// 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
// packages/shared/src/validators/*; packages/shared
// package.json license=MIT, root LICENSE MIT; no
// enterprise/ee/AGPL/BSL/SSPL paths), upstream not
// checked out or copied; see sidecar/NOTICE.md and
// compliance/DUAL-ENGINE-SBOM.json.
//
// JARVIS adaptations, registered not hidden:
// Python strip/lower/ISO-parse/equality probes
// stay Python; only their typed facts enter IPC.
// Narrowing registered: bounded plain records
// with integer lengths/codes/deltas and boolean
// row facts. Quirks preserved: due inclusion is
// scheduled_at <= now (delta >= 0), a corrupt
// scheduled_at only raises for a same-Space
// scheduled row (old short-circuit order), and
// cancel of a non-cancellable draft is False,
// not an error.
//
// Space guard layer + JSON dispatch are the
// JARVIS seam: drafts are bound to a Space, so
// calls travel under that Space envelope
// (global_legacy only for the empty-Space
// refusal and the unbound ledger-shape phase); a
// payload claiming a Space must claim the
// envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class SocialQueueCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "SocialQueueCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new SocialQueueCoreError(reason, message, params);
}

type Verdict = Record<string, unknown>;
type Fact = Record<string, unknown>;

function asObj(value: unknown): Fact {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Fact)
    : {};
}

function boolFact(fact: Fact, key: string): boolean {
  const value = fact[key];
  if (typeof value !== "boolean") {
    return fail(
      "bad_facts", `social queue fact ${key} is not boolean`);
  }
  return value;
}

function intFact(fact: Fact, key: string): number {
  const value = fact[key];
  if (typeof value !== "number" || !Number.isInteger(value)) {
    return fail(
      "bad_facts", `social queue fact ${key} is not an integer`);
  }
  return value;
}

function rowsFact(params: Fact): Fact[] {
  const value = params.rows;
  if (!Array.isArray(value)) {
    return fail("bad_facts", "social queue fact rows is not an array");
  }
  return value.map(asObj);
}

function spaceGate(params: Fact): boolean {
  return intFact(params, "space_len") > 0;
}

const PLATFORM_COUNT = 10;
const BODY_LIMIT = 5000;
const STATUS_SCHEDULED = 0;
const STATUS_PENDING = 1;

function judgeSpace(params: Fact): Verdict {
  return spaceGate(params)
    ? { action: "ok" } : { action: "raise_space" };
}

function judgeAdd(params: Fact): Verdict {
  if (!spaceGate(params)) return { action: "raise_space" };
  const code = intFact(params, "platform_code");
  if (code < 0 || code >= PLATFORM_COUNT) {
    return { action: "raise_platform" };
  }
  const bodyLen = intFact(params, "body_len");
  if (bodyLen === 0) return { action: "raise_body" };
  if (!boolFact(params, "parse_ok")) {
    return { action: "raise_time_format" };
  }
  if (!boolFact(params, "has_tz")) {
    return { action: "raise_time_tz" };
  }
  return { action: "add", text_len: Math.min(bodyLen, BODY_LIMIT) };
}

function judgeDueGate(params: Fact): Verdict {
  if (!spaceGate(params)) return { action: "raise_space" };
  if (!boolFact(params, "parse_ok")) {
    return { action: "raise_time_format" };
  }
  if (!boolFact(params, "has_tz")) {
    return { action: "raise_time_tz" };
  }
  return { action: "ok" };
}

function judgeLoad(params: Fact): Verdict {
  // file_state: 0 missing, 1 unreadable, 2 read.
  const fileState = intFact(params, "file_state");
  if (fileState === 0) return { action: "empty" };
  if (fileState === 1) return { action: "raise_unreadable" };
  if (!boolFact(params, "json_ok")) return { action: "raise_json" };
  if (!boolFact(params, "root_is_dict")) {
    return { action: "raise_root" };
  }
  // drafts_state: 0 absent, 1 list, 2 other.
  if (intFact(params, "drafts_state") === 2) {
    return { action: "raise_drafts" };
  }
  return { action: "ok" };
}

function judgeList(params: Fact): Verdict {
  if (!spaceGate(params)) return { action: "raise_space" };
  const indices: number[] = [];
  rowsFact(params).forEach((row, index) => {
    if (boolFact(row, "space_match")) indices.push(index);
  });
  return { action: "ok", indices };
}

function judgeDueRows(params: Fact): Verdict {
  const indices: number[] = [];
  const rows = rowsFact(params);
  for (let index = 0; index < rows.length; index += 1) {
    const row = rows[index];
    if (!boolFact(row, "space_match")) continue;
    if (intFact(row, "status_code") !== STATUS_SCHEDULED) continue;
    if (!boolFact(row, "parse_ok")) {
      return { action: "raise_time_format", index };
    }
    if (!boolFact(row, "has_tz")) {
      return { action: "raise_time_tz", index };
    }
    if (intFact(row, "delta_us") >= 0) indices.push(index);
  }
  return { action: "ok", indices };
}

function firstMatch(rows: Fact[]): number {
  for (let index = 0; index < rows.length; index += 1) {
    if (boolFact(rows[index], "match")) return index;
  }
  return -1;
}

function judgeRequest(params: Fact): Verdict {
  if (!spaceGate(params)) return { action: "raise_space" };
  const rows = rowsFact(params);
  const index = firstMatch(rows);
  if (index < 0) return { action: "raise_missing" };
  if (intFact(rows[index], "status_code") !== STATUS_SCHEDULED) {
    return { action: "raise_status", index };
  }
  return { action: "ok", index };
}

function judgeCancel(params: Fact): Verdict {
  if (!spaceGate(params)) return { action: "raise_space" };
  const rows = rowsFact(params);
  const index = firstMatch(rows);
  if (index < 0) return { action: "keep" };
  const status = intFact(rows[index], "status_code");
  if (status === STATUS_SCHEDULED || status === STATUS_PENDING) {
    return { action: "cancel", index };
  }
  return { action: "keep" };
}

function judge(method: string, params: Fact): Verdict {
  if (method !== "social_queue") {
    return fail(
      "unknown_method",
      `unknown social queue method: ${method}`);
  }
  switch (params.phase) {
    case "space": return judgeSpace(params);
    case "add": return judgeAdd(params);
    case "due_gate": return judgeDueGate(params);
    case "load": return judgeLoad(params);
    case "list": return judgeList(params);
    case "due_rows": return judgeDueRows(params);
    case "request": return judgeRequest(params);
    case "cancel": return judgeCancel(params);
    default:
      return fail(
        "unknown_phase",
        `unknown social queue phase: ${String(params.phase)}`);
  }
}

export interface SocialQueueRequest {
  space_id?: unknown;
  method?: unknown;
  params?: unknown;
}

function guardSpace(envelope: string, claimed: unknown): void {
  if (claimed === undefined || claimed === null) return;
  const value = typeof claimed === "string" ? claimed.trim() : "";
  if (value && value !== envelope) {
    fail(
      "space_mismatch",
      "payload space does not match envelope space");
  }
}

export function dispatchSocialQueue(
  request: SocialQueueRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string"
      ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.social_queue_space_id);
  return judge(String(request.method), params);
}

const invokedPath = process.argv[1];
if (invokedPath
    && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as SocialQueueRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchSocialQueue(request),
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
