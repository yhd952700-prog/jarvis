// Disk-full judgement core: the deterministic
// verdict behind is_disk_full_error in
// src/common/disk_pressure.py -- whether an
// exception was caused by a full disk / exceeded
// quota. The former Python judgement is deleted;
// this core is the ONE authority. It stores
// nothing and reads nothing -- Python keeps the
// probes as the data plane, staged in the legacy
// order so short-circuits keep their exact probe
// sequence: head (None, then type name), code
// (sqlite_errorcode), text only when the primary
// code is IOERR, errno, then final text. Typed
// facts only cross IPC (type name, exact stored
// sqlite code / errno integers, platform EDQUOT
// flag, substring-presence flags); the exception
// text itself never crosses. A core outage fails
// closed: no verdict is fabricated either way.
// Cold path only: write-failure classification in
// backup / chaos-drill / disk monitor error paths,
// never a render loop.
//
// Upstream provenance: validator judgement form
// after Paperclip (MIT, commit
// 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77)
// packages/shared/src/validators/*. Directory-
// level licence: packages/shared/package.json
// declares "license": "MIT", covered by the
// repository root LICENSE (MIT); no upstream
// root NOTICE, and no enterprise/ee/AGPL/BSL/
// SSPL code in these paths. See sidecar/NOTICE.md
// and compliance/DUAL-ENGINE-SBOM.json. Upstream
// source was not checked out or copied.
//
// JARVIS adaptations, registered not hidden
// (carried over from the deleted Python
// judgement): the rule is JARVIS's own classifier,
// moved here verbatim. Quirks preserved: an
// AuditDiskFullError type name alone is true
// before any attribute probe; sqlite extended
// codes mask to the primary code (code & 0xFF,
// negative codes included); IOERR without
// disk-full text is false outright and never
// falls through to the errno check; BUSY / LOCKED
// and other codes fall through; bool code / errno
// values read as their stored 0/1 integers and
// match nothing; EDQUOT (122) counts only where
// the platform defines it. Narrowing registered:
// exact stored integer values are extracted
// (unbound as_integer_ratio), so overridden
// __and__ / __eq__ / __hash__ on an int subclass
// is not honoured; the exception text is read
// from its underlying string storage and
// lower-cased locally, so a str subclass lying
// about lower() is not reproduced; the substring
// vocabulary stays adapter-side as fact-extraction
// flags, precedence and the any-verdict live here.
//
// Space guard layer + JSON dispatch are the
// JARVIS seam: judgement travels under the
// global_legacy envelope (host disk state is
// owner-global and no Space data crosses); a
// payload claiming a Space must claim the
// envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class DiskFullCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "DiskFullCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new DiskFullCoreError(reason, message, params);
}

type Verdict = Record<string, unknown>;

function asObj(value: unknown): Record<string, unknown> {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : {};
}

function errorSource(params: Record<string, unknown>): string | null {
  const value = params.error_source;
  if (value === null || value === undefined) return null;
  if (typeof value !== "string" || !value) {
    return fail("bad_facts", "disk full error_source is not a string");
  }
  return value;
}

function intFact(
  params: Record<string, unknown>,
  key: string,
): bigint | null {
  const fact = asObj(params[key]);
  if (fact.kind === "none" || fact.kind === "other") return null;
  if (fact.kind !== "int" || typeof fact.value !== "string") {
    return fail("bad_facts", `disk full ${key} fact is malformed`);
  }
  try {
    return BigInt(fact.value);
  } catch {
    return fail("bad_facts", `disk full ${key} value is not an integer`);
  }
}

const SQLITE_FULL = 13n;
const SQLITE_IOERR = 10n;
const ENOSPC = 28n;
const EDQUOT = 122n;
const SUBSTRING_COUNT = 6;

function diskFull(params: Record<string, unknown>): Verdict {
  const source = errorSource(params);
  if (source !== null) return { action: "raise", source };
  switch (params.phase) {
    case "head": {
      if (typeof params.is_none !== "boolean") {
        return fail("bad_facts", "disk full is_none is not a boolean");
      }
      if (params.is_none) return { action: "verdict", value: false };
      if (
        params.type_name !== null &&
        typeof params.type_name !== "string"
      ) {
        return fail("bad_facts", "disk full type_name is not a string");
      }
      if (params.type_name === "AuditDiskFullError") {
        return { action: "verdict", value: true };
      }
      return { action: "continue", next: "code" };
    }
    case "code": {
      const code = intFact(params, "code");
      if (code !== null) {
        const primary = code & 0xffn;
        if (primary === SQLITE_FULL) {
          return { action: "verdict", value: true };
        }
        if (primary === SQLITE_IOERR) {
          return { action: "continue", next: "text" };
        }
      }
      return { action: "continue", next: "errno" };
    }
    case "errno": {
      if (typeof params.edquot_present !== "boolean") {
        return fail(
          "bad_facts",
          "disk full edquot_present is not a boolean",
        );
      }
      const errNo = intFact(params, "errno");
      if (
        errNo !== null &&
        (errNo === ENOSPC ||
          (params.edquot_present && errNo === EDQUOT))
      ) {
        return { action: "verdict", value: true };
      }
      return { action: "continue", next: "text" };
    }
    case "text": {
      const present = params.present;
      if (
        !Array.isArray(present) ||
        present.length !== SUBSTRING_COUNT ||
        present.some((flag) => typeof flag !== "boolean")
      ) {
        return fail(
          "bad_facts",
          "disk full present is not six boolean flags",
        );
      }
      return { action: "verdict", value: present.some(Boolean) };
    }
    default:
      return fail(
        "bad_facts",
        `unknown disk full phase: ${String(params.phase)}`,
      );
  }
}

export interface DiskFullRequest {
  space_id?: unknown;
  method?: unknown;
  params?: unknown;
}

function guardSpace(envelope: string, claimed: unknown): void {
  if (claimed === undefined || claimed === null) return;
  const value = typeof claimed === "string" ? claimed.trim() : "";
  if (value && value !== envelope) {
    fail("space_mismatch", "payload space does not match envelope space");
  }
}

export function dispatchDiskFull(
  request: DiskFullRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.disk_full_space_id);
  switch (request.method) {
    case "disk_full_judgement":
      return diskFull(params);
    default:
      return fail(
        "unknown_method",
        `unknown disk full method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as DiskFullRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchDiskFull(request),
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
