// Upload scan judgement core: deterministic
// verdicts behind src/security/upload_scan.py
// -- EICAR/archive entry, size and bomb-ratio
// thresholds, traversal/macro/corrupt/OLE
// findings in legacy order, ClamAV sequencing
// and final ok/scanner verdict. Former Python
// judgement deleted; this core is ONE
// authority. Python keeps probes (zipfile/
// tarfile/ClamAV subprocess); typed facts only
// cross IPC (booleans, counts, sizes). File
// bytes/filenames never cross IPC. Fail
// closed. Production caller: gateway/files
// upload + tus. Validator form after Paperclip
// MIT 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77
// packages/shared/src/validators/*; no
// enterprise/ee paths; upstream not copied.
import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class UploadScanCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(reason: string, message: string,
    params: Record<string, unknown> = {}) {
    super(message);
    this.name = "UploadScanCoreError";
    this.reason = reason;
    this.params = params;
  }
}
function fail(reason: string, message: string,
  params: Record<string, unknown> = {}): never {
  throw new UploadScanCoreError(reason, message, params);
}
type Verdict = Record<string, unknown>;
type Facts = Record<string, unknown>;
function asObj(v: unknown): Facts {
  return v && typeof v === "object" && !Array.isArray(v)
    ? (v as Facts) : {};
}
function invalid(): never {
  return fail("invalid_facts",
    "upload scan facts carry no verdict");
}
function bool(f: Facts, k: string): boolean {
  if (typeof f[k] !== "boolean") return invalid();
  return f[k] as boolean;
}
function count(f: Facts, k: string): number {
  const v = f[k];
  if (typeof v !== "number" || !Number.isInteger(v) ||
      v < 0) return invalid();
  return v;
}
const MAX_ENTRIES = 10000;
const MAX_RATIO = 100;
const MAX_TOTAL = 2 * 1024 ** 3;
const RATIO_FLOOR = 10 * 1024 ** 2;
function gate(p: Facts): Verdict {
  switch (p.phase) {
    case "preliminary": {
      const eicar = bool(p, "eicar");
      const kind = p.archive_kind;
      if (kind !== "zip" && kind !== "tar" &&
          kind !== "none") return invalid();
      const corrupt = bool(p, "archive_corrupt");
      const entries = count(p, "entry_count");
      const total = count(p, "total_uncompressed");
      const dataLen = count(p, "data_len");
      const bad = bool(p, "any_bad_member");
      const macro = bool(p, "any_macro");
      const ole = bool(p, "ole_compound");
      const findings: string[] = [];
      if (eicar) findings.push("eicar_test_signature");
      if (corrupt) {
        findings.push("archive_corrupt");
      } else if (kind === "zip") {
        if (entries > MAX_ENTRIES) {
          findings.push("archive_too_many_entries");
        }
        if (total > MAX_TOTAL) {
          findings.push("archive_uncompressed_too_large");
        }
        if (dataLen > 0 &&
            total / Math.max(dataLen, 1) > MAX_RATIO &&
            total > RATIO_FLOOR) {
          findings.push("archive_bomb_ratio");
        }
        if (bad) findings.push("archive_path_traversal");
        if (macro) findings.push("office_macro_present");
      } else if (kind === "tar") {
        if (entries > MAX_ENTRIES) {
          findings.push("archive_too_many_entries");
        }
        if (bad) findings.push("archive_path_traversal");
        if (macro) findings.push("office_macro_present");
      }
      if (ole) findings.push("ole_compound_legacy_office");
      return { findings, run_clamav: findings.length === 0 };
    }
    case "final": {
      const prior = count(p, "finding_count");
      const present = bool(p, "clamav_present");
      const ran = bool(p, "clamav_ran");
      const error = bool(p, "clamav_error");
      const rc = p.clamav_returncode;
      if (rc !== null &&
          (typeof rc !== "number" ||
           !Number.isInteger(rc))) return invalid();
      if (!present || prior > 0) {
        return { append: null, scanner: "builtin-archive",
          ok: prior === 0 };
      }
      if (error || !ran) {
        return { append: "clamav_unavailable",
          scanner: "builtin-archive", ok: false };
      }
      const infected = rc === 1;
      return { append: infected ? "clamav_infected" : null,
        scanner: "clamav+builtin-archive",
        ok: !infected };
    }
    default:
      return fail("unknown_phase",
        `unknown upload scan phase: ${String(p.phase)}`);
  }
}
export interface UploadScanRequest {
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
const METHODS = new Set(["scan"]);
export function dispatchUploadScan(
  request: UploadScanRequest,
): Record<string, unknown> {
  const envelope =
    typeof request.space_id === "string"
      ? request.space_id.trim() : "";
  if (!envelope) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelope, params.space_id);
  guardSpace(envelope, params.upload_scan_space_id);
  if (typeof request.method !== "string" ||
      !METHODS.has(request.method)) {
    return fail("unknown_method",
      `unknown upload scan method: ${String(request.method)}`);
  }
  return gate(params);
}
const invokedPath = process.argv[1];
if (invokedPath &&
    import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8")) as UploadScanRequest;
    process.stdout.write(JSON.stringify(
      { ok: true, result: dispatchUploadScan(request) }));
  } catch (error) {
    const err = error as Error & {
      reason?: string; params?: Record<string, unknown> };
    process.stdout.write(JSON.stringify({ ok: false,
      error: { name: err.name, message: err.message,
        reason: err.reason, params: err.params } }));
    process.exitCode = 1;
  }
}
