// ACL judgement core: deterministic fail-closed
// gates behind src/common/windows_acl.py and
// src/common/fs_permissions.py -- POSIX mode
// owner-only mask, Windows DACL protected bit,
// ACE type / inherited flag / current-user SID
// membership. Former Python judgement deleted;
// this core is ONE authority. Python keeps
// probes (stat mode, descriptor control bit,
// ACE type+flags, SID equality boolean) and
// execution (chmod, SetNamedSecurityInfo,
// secure delete); typed facts only cross IPC.
// Path and SID text never cross IPC. An
// unavailable core is read by callers as
// "not restricted" (fail closed), never as a
// fabricated pass. Production callers: secret
// store, auth, recovery handoff, totp,
// voiceprint, jwt handler.
// Validator form after Paperclip MIT
// 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77
// packages/shared/src/validators/*; no
// enterprise/ee paths; upstream not copied.
import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class AclCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(reason: string, message: string,
    params: Record<string, unknown> = {}) {
    super(message);
    this.name = "AclCoreError";
    this.reason = reason;
    this.params = params;
  }
}
function fail(reason: string, message: string,
  params: Record<string, unknown> = {}): never {
  throw new AclCoreError(reason, message, params);
}
type Facts = Record<string, unknown>;
function asObj(v: unknown): Facts {
  return v && typeof v === "object" && !Array.isArray(v)
    ? (v as Facts) : {};
}
function invalid(): never {
  return fail("invalid_facts",
    "acl facts carry no verdict");
}
function bool(f: Facts, k: string): boolean {
  if (typeof f[k] !== "boolean") return invalid();
  return f[k] as boolean;
}
function numOrNull(f: Facts, k: string): number | null {
  if (f[k] === null) return null;
  if (typeof f[k] !== "number" ||
      !Number.isFinite(f[k] as number)) return invalid();
  return f[k] as number;
}
function num(f: Facts, k: string): number {
  const v = numOrNull(f, k);
  if (v === null) return invalid();
  return v;
}

// POSIX owner-only: no group/other permission
// bits (0o077). A probe error (mode null) is
// not restricted. File-type and owner bits do
// not affect the verdict, matching the former
// stat.S_IMODE(...) & 0o077 == 0 gate.
const GROUP_OTHER_MASK = 0o077;
function modeGate(f: Facts): Record<string, unknown> {
  const mode = numOrNull(f, "mode");
  const valid = mode !== null &&
    (Math.trunc(mode) & GROUP_OTHER_MASK) === 0;
  return { valid };
}

interface AceFact {
  type: number;
  flags: number;
  sidMatches: boolean;
}
function aceFacts(f: Facts): AceFact[] {
  const raw = f["entries"];
  if (!Array.isArray(raw)) return invalid();
  return raw.map((item) => {
    const e = asObj(item);
    return {
      type: num(e, "type"),
      flags: num(e, "flags"),
      sidMatches: bool(e, "sid_matches"),
    };
  });
}
function daclValid(f: Facts): boolean {
  // Former order: non-Windows never passes the
  // DACL gate, a missing DACL never passes, an
  // empty DACL never passes; every ACE must be
  // an explicit (non-inherited) allow ACE for
  // the current user. Probe errors arrive as
  // probe_ok=false and fail closed.
  if (!bool(f, "is_nt") || !bool(f, "dacl_present") ||
      !bool(f, "probe_ok")) {
    return false;
  }
  const entries = aceFacts(f);
  if (entries.length === 0) return false;
  const allowedType = num(f, "allowed_type");
  const inheritedFlag = num(f, "inherited_flag");
  return entries.every((e) =>
    e.type === allowedType &&
    (Math.trunc(e.flags) & Math.trunc(inheritedFlag)) === 0 &&
    e.sidMatches);
}
function daclGate(f: Facts): Record<string, unknown> {
  return { valid: daclValid(f) };
}
function fsDaclGate(f: Facts): Record<string, unknown> {
  // fs_permissions Windows read-back: the DACL
  // must also be protected from inheritance
  // (SE_DACL_PROTECTED probed in Python), on
  // top of the current-user-only DACL gate.
  const valid = bool(f, "protected") && daclValid(f);
  return { valid };
}

export interface AclRequest {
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
const METHODS = new Set([
  "mode_gate", "dacl_gate", "fs_dacl_gate",
]);
export function dispatchAcl(
  request: AclRequest,
): Record<string, unknown> {
  const envelope =
    typeof request.space_id === "string"
      ? request.space_id.trim() : "";
  if (!envelope) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelope, params.space_id);
  guardSpace(envelope, params.acl_space_id);
  if (typeof request.method !== "string" ||
      !METHODS.has(request.method)) {
    return fail("unknown_method",
      `unknown acl method: ${String(request.method)}`);
  }
  if (request.method === "mode_gate") {
    return modeGate(params);
  }
  if (request.method === "dacl_gate") {
    return daclGate(params);
  }
  return fsDaclGate(params);
}
const invokedPath = process.argv[1];
if (invokedPath &&
    import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8")) as AclRequest;
    process.stdout.write(JSON.stringify(
      { ok: true, result: dispatchAcl(request) }));
  } catch (error) {
    const err = error as Error & {
      reason?: string; params?: Record<string, unknown> };
    process.stdout.write(JSON.stringify({ ok: false,
      error: { name: err.name, message: err.message,
        reason: err.reason, params: err.params } }));
    process.exitCode = 1;
  }
}
