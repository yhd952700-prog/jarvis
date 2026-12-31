// Office esign judgement core: deterministic
// verdicts behind src/office/esign.py --
// Space/text gates, document sha shape,
// status transition table, no-self-approve
// and signer-match gates in legacy order.
// Former Python judgement deleted; this core
// is ONE authority. Python keeps probes
// (hashing, sqlite store); typed facts only
// cross IPC (booleans, status/action enums).
// Title/signer/contact/refs never cross IPC.
// Fail closed. Production caller:
// gateway/office_api. Validator form after
// Paperclip MIT
// 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77
// packages/shared/src/validators/*; no
// enterprise/ee paths; upstream not copied.
import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class OfficeEsignCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(reason: string, message: string,
    params: Record<string, unknown> = {}) {
    super(message);
    this.name = "OfficeEsignCoreError";
    this.reason = reason;
    this.params = params;
  }
}
function fail(reason: string, message: string,
  params: Record<string, unknown> = {}): never {
  throw new OfficeEsignCoreError(reason, message, params);
}
type Verdict = Record<string, unknown>;
type Facts = Record<string, unknown>;
function asObj(v: unknown): Facts {
  return v && typeof v === "object" && !Array.isArray(v)
    ? (v as Facts) : {};
}
function invalid(): never {
  return fail("invalid_facts",
    "office esign facts carry no verdict");
}
function probeError(f: Facts): Verdict | null {
  if (f.outcome !== "error") return null;
  const s = f.error_stage;
  return typeof s === "string" && s
    ? { action: "raise", source: s } : invalid();
}
function boolGate(f: Facts, key: string,
  t: Verdict, fl: Verdict): Verdict {
  const e = probeError(f);
  if (e) return e;
  if (f[key] === true) return t;
  if (f[key] === false) return fl;
  return invalid();
}
const TRANSITIONS: Record<string, [string, string]> = {
  request_approval: ["draft", "pending_approval"],
  record_approval: ["pending_approval", "approved"],
  record_external_send: ["approved", "send_recorded"],
  record_signature: ["send_recorded", "signature_recorded"],
};
function gate(p: Facts): Verdict {
  switch (p.phase) {
    case "space":
      return boolGate(p, "empty",
        { action: "refuse_space" }, { action: "proceed" });
    case "text": {
      const e = probeError(p);
      if (e) return e;
      if (typeof p.empty !== "boolean" ||
          typeof p.too_long !== "boolean" ||
          typeof p.limit !== "number") return invalid();
      if (p.empty) return { action: "refuse_text_empty" };
      if (p.too_long) {
        return { action: "refuse_text_long", limit: p.limit };
      }
      return { action: "proceed", limit: p.limit };
    }
    case "sha": {
      const e = probeError(p);
      if (e) return e;
      if (typeof p.has_bytes !== "boolean" ||
          typeof p.sha_valid !== "boolean") return invalid();
      return p.has_bytes || p.sha_valid
        ? { action: "proceed" } : { action: "refuse_sha" };
    }
    case "transition": {
      const e = probeError(p);
      if (e) return e;
      const t = typeof p.transition === "string"
        ? TRANSITIONS[p.transition] : undefined;
      if (!t || typeof p.exists !== "boolean" ||
          typeof p.status !== "string") return invalid();
      if (!p.exists) return { action: "refuse_missing" };
      if (p.status !== t[0]) {
        return { action: "refuse_status", expect: t[0] };
      }
      return { action: "proceed", expect: t[0], target: t[1] };
    }
    case "approve": {
      const e = probeError(p);
      if (e) return e;
      if (typeof p.exists !== "boolean" ||
          typeof p.is_creator !== "boolean" ||
          typeof p.is_requester !== "boolean") return invalid();
      if (!p.exists) return { action: "refuse_missing" };
      if (p.is_creator || p.is_requester) {
        return { action: "refuse_self_approve" };
      }
      return { action: "proceed" };
    }
    case "signer": {
      const e = probeError(p);
      if (e) return e;
      if (typeof p.exists !== "boolean" ||
          typeof p.matches !== "boolean") return invalid();
      if (!p.exists) return { action: "refuse_missing" };
      return p.matches
        ? { action: "proceed" } : { action: "refuse_signer" };
    }
    default:
      return fail("unknown_phase",
        `unknown office esign phase: ${String(p.phase)}`);
  }
}
export interface OfficeEsignRequest {
  space_id?: unknown;
  method?: unknown;
  params?: unknown;
}
function guardSpace(envelope: string, claimed: unknown): void {
  if (claimed === undefined || claimed === null) return;
  const v = typeof claimed === "string" ? claimed.trim() : "";
  if (v && v !== envelope) {
    fail("space_mismatch",
      "payload space does not match envelope space");
  }
}
const METHODS = new Set(["create", "request_approval",
  "record_approval", "record_external_send",
  "record_signature", "get", "list"]);
export function dispatchOfficeEsign(
  request: OfficeEsignRequest,
): Record<string, unknown> {
  const envelope =
    typeof request.space_id === "string"
      ? request.space_id.trim() : "";
  if (!envelope) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelope, params.space_id);
  guardSpace(envelope, params.office_esign_space_id);
  if (typeof request.method !== "string" ||
      !METHODS.has(request.method)) {
    return fail("unknown_method",
      `unknown office esign method: ${String(request.method)}`);
  }
  return gate(params);
}
const invokedPath = process.argv[1];
if (invokedPath &&
    import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8")) as OfficeEsignRequest;
    process.stdout.write(JSON.stringify(
      { ok: true, result: dispatchOfficeEsign(request) }));
  } catch (error) {
    const err = error as Error & {
      reason?: string; params?: Record<string, unknown> };
    process.stdout.write(JSON.stringify({ ok: false,
      error: { name: err.name, message: err.message,
        reason: err.reason, params: err.params } }));
    process.exitCode = 1;
  }
}
