// Console contract core: the frontend/backend contract
// stamp judgement (build_stamp signs each present surface
// and refuses when both are empty; verify_console_set
// order: an index must be present, dual-address stamps
// must be byte-equal, a stamp must exist, parse and carry
// the schema, the declared contract must equal the
// backend declaration, the console surface needs its
// index/fingerprint/count, a stamp declaring console
// with no console files refuses, a declared ui2 surface
// needs its index/fingerprint/count, a present but
// unsigned ui2 refuses, the frontend version must equal
// the release version when given; verify_health needs a
// running contract equal to the stamp; installed-tree
// applicability is either frontend tree present; package
// and files-under entry selection) as deterministic
// verdict codes. This core stores nothing and reads
// nothing -- Python keeps file/zip IO, the SHA256
// fingerprints, the ast backend-contract extraction,
// stamp parsing and every message text as single truth
// and passes typed facts only: presence / equality /
// match booleans and entry-kind enums. Paths,
// fingerprints, contract versions, release versions and
// stamp text never cross IPC; verdicts return codes
// mapped back locally.
//
// Upstream provenance: validator judgement form after
// Paperclip (MIT, commit
// 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77)
// packages/shared/src/validators/*. Directory-level
// licence: packages/shared/package.json declares
// "license": "MIT", covered by the repository root
// LICENSE (MIT); no upstream root NOTICE, and no
// enterprise/ee/AGPL/BSL/SSPL code in these paths. See
// sidecar/NOTICE.md and compliance/DUAL-ENGINE-SBOM.json.
//
// JARVIS adaptations, registered not hidden (carried over
// from the deleted Python judgement in
// src/upgrade/console_contract.py): the rules are
// JARVIS's own judgement, moved here verbatim so the
// contract stamp has ONE authority; the Python copy is
// deleted. Quirks preserved: the missing-index check
// runs before stamp checks; mirror drift is judged
// before stamp presence/parse; backend extraction
// failure is its own code after the schema check; the
// console branch runs on console files present (index
// re-checked inside), the ui2 branch on the stamp
// declaring ui2, and present-but-unsigned ui2 refuses
// only in the else branch; count int() conversion
// failure is a distinct code at the count position;
// version is checked last and only when given.
// Sidecar unavailable fails closed in Python with
// FrontendContractError: upgrade/self-check refuse
// instead of fabricating a matching verdict.
//
// Space guard layer + JSON dispatch are the JARVIS seam:
// contract judgement is process-global judgement over
// already-read facts, so calls travel under the
// global_legacy envelope bucket; the signed envelope
// Space must match the params Space (enforced in
// server.ts), and a payload claiming a Space must claim
// the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class ConsoleContractCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;

  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "ConsoleContractCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new ConsoleContractCoreError(reason, message, params);
}

type Obj = Record<string, unknown>;

function asObj(value: unknown): Obj {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? (value as Obj)
    : {};
}

function boolFact(params: Obj, key: string): boolean {
  return params[key] === true;
}

function verdict(code: string, extra: Obj = {}): Record<string, unknown> {
  return { ok: code === "ok", code, ...extra };
}

function buildStampVerdict(params: Obj): Record<string, unknown> {
  const signConsole = boolFact(params, "console_present");
  const signUi2 = boolFact(params, "ui2_present");
  if (!signConsole && !signUi2) {
    return verdict("empty", { sign_console: false, sign_ui2: false });
  }
  return verdict("ok", { sign_console: signConsole, sign_ui2: signUi2 });
}

function verifySetVerdict(p: Obj): Record<string, unknown> {
  if (!boolFact(p, "console_index_present")
      && !boolFact(p, "ui2_index_present")) {
    return verdict("missing_index");
  }
  if (boolFact(p, "stamp_primary_present")
      && boolFact(p, "stamp_legacy_present")
      && !boolFact(p, "stamp_mirror_equal")) {
    return verdict("stamp_mirror_mismatch");
  }
  if (!boolFact(p, "stamp_primary_present")
      && !boolFact(p, "stamp_legacy_present")) {
    return verdict("stamp_missing");
  }
  if (!boolFact(p, "stamp_parse_ok")) return verdict("stamp_unparseable");
  if (!boolFact(p, "stamp_is_dict") || !boolFact(p, "stamp_schema_match")) {
    return verdict("stamp_schema");
  }
  if (!boolFact(p, "backend_extract_ok")) {
    return verdict("backend_unreadable");
  }
  if (!boolFact(p, "backend_present")) return verdict("backend_missing");
  if (!boolFact(p, "declared_eq_backend")) {
    return verdict("contract_mismatch");
  }
  if (boolFact(p, "console_files_present")) {
    if (!boolFact(p, "console_index_present")) {
      return verdict("console_missing_index");
    }
    if (!boolFact(p, "console_fingerprint_match")) {
      return verdict("console_fingerprint");
    }
    if (!boolFact(p, "console_count_parse_ok")) {
      return verdict("console_count_invalid");
    }
    if (!boolFact(p, "console_count_match")) {
      return verdict("console_count");
    }
  } else if (boolFact(p, "console_declared")) {
    return verdict("console_declared_absent");
  }
  if (boolFact(p, "ui2_declared")) {
    if (!boolFact(p, "ui2_index_present")) {
      return verdict("ui2_missing_index");
    }
    if (!boolFact(p, "ui2_fingerprint_match")) {
      return verdict("ui2_fingerprint");
    }
    if (!boolFact(p, "ui2_count_parse_ok")) {
      return verdict("ui2_count_invalid");
    }
    if (!boolFact(p, "ui2_count_match")) return verdict("ui2_count");
  } else if (boolFact(p, "ui2_files_present")) {
    return verdict("ui2_unsigned");
  }
  if (boolFact(p, "version_given") && !boolFact(p, "version_match")) {
    return verdict("version_mismatch");
  }
  return verdict("ok");
}

function verifyHealthVerdict(p: Obj): Record<string, unknown> {
  if (!boolFact(p, "running_present")) return verdict("health_missing");
  if (!boolFact(p, "running_eq_expected")) {
    return verdict("health_mismatch");
  }
  return verdict("ok");
}

function entriesOf(p: Obj): Obj[] {
  return Array.isArray(p.entries) ? p.entries.map(asObj) : [];
}

function packageSelectVerdict(p: Obj): Record<string, unknown> {
  const include: number[] = [];
  entriesOf(p).forEach((entry, index) => {
    if (!boolFact(entry, "is_dir") && entry.kind !== "other") {
      include.push(index);
    }
  });
  return verdict("ok", { include });
}

function filesSelectVerdict(p: Obj): Record<string, unknown> {
  const consoleIdx: number[] = [];
  const ui2Idx: number[] = [];
  entriesOf(p).forEach((entry, index) => {
    if (boolFact(entry, "stamp")) return;
    if (boolFact(entry, "console_prefix")) consoleIdx.push(index);
    if (boolFact(entry, "ui2_prefix")) ui2Idx.push(index);
  });
  return verdict("ok", { console: consoleIdx, ui2: ui2Idx });
}

export interface ConsoleContractRequest {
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

export function dispatchConsoleContract(
  request: ConsoleContractRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.console_contract_space_id);
  switch (request.method) {
    case "build_stamp":
      return buildStampVerdict(params);
    case "verify_set":
      return verifySetVerdict(params);
    case "verify_health":
      return verifyHealthVerdict(params);
    case "installed_applicable":
      return verdict("ok", {
        applicable: boolFact(params, "console_dir_present")
          || boolFact(params, "ui2_dir_present"),
      });
    case "package_select":
      return packageSelectVerdict(params);
    case "files_select":
      return filesSelectVerdict(params);
    default:
      return fail(
        "unknown_method",
        `unknown console contract method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as ConsoleContractRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchConsoleContract(request),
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
