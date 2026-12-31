// Offline capability status judgement core: the
// degraded-mode judgement of the offline status
// face (online truthiness -> online/degraded mode,
// real-backend selection -- the stub test double is
// never selected, the first available real backend
// wins, else the first real backend, else none --,
// local_model availability from the selected
// backend, local_files/local_scheduler always
// available, and the three cloud capabilities
// available only while online) as a deterministic
// plan. This core stores nothing and reads
// nothing -- Python keeps the connectivity probe
// and the local-model harness as single truth and
// passes typed facts only: the online truthiness
// boolean and, per backend, its harness id and
// available truthiness boolean. Probe detail,
// backend detail, harness tier and checked_at
// never cross IPC; Python refills them locally.
// Probe/harness IO stays Python.
//
// Upstream provenance: validator judgement form
// after Paperclip (MIT, commit
// 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77)
// packages/shared/src/validators/*. Directory-level
// licence: packages/shared/package.json declares
// "license": "MIT", covered by the repository root
// LICENSE (MIT); no upstream root NOTICE, and no
// enterprise/ee/AGPL/BSL/SSPL code in these paths.
// See sidecar/NOTICE.md and
// compliance/DUAL-ENGINE-SBOM.json.
//
// JARVIS adaptations, registered not hidden
// (carried over from the deleted Python judgement
// in src/gateway/offline.py): the rules are
// JARVIS's own judgement, moved here verbatim so
// offline status has ONE authority; the Python
// copy is deleted. Quirks preserved: only the
// exact harness id "stub" is the test double (a
// differently-cased id is a real backend), an
// unavailable first real backend is still the
// selected one when none is available (its detail
// is reported), and local files/scheduler stay
// available in both modes. Sidecar unavailable
// fails closed in Python: no online/offline
// verdict is fabricated.
//
// Space guard layer + JSON dispatch are the JARVIS
// seam: offline status is process-global (the
// gateway owns the human gate) and travels under
// the global_legacy envelope; a payload claiming
// a Space must claim the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class OfflineStatusCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;

  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "OfflineStatusCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new OfflineStatusCoreError(reason, message, params);
}

type Obj = Record<string, unknown>;

function asObj(value: unknown): Obj {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? (value as Obj)
    : {};
}

const LOCAL_CAPABILITIES = [
  "local_model",
  "local_files",
  "local_scheduler",
] as const;
const CLOUD_CAPABILITIES = [
  "cloud_models",
  "web_search",
  "cloud_sync",
] as const;

function statusPlan(params: Obj): Record<string, unknown> {
  const online = params.online === true;
  const backends = Array.isArray(params.backends) ? params.backends : [];
  let firstReal = -1;
  let selected = -1;
  backends.forEach((raw, index) => {
    const backend = asObj(raw);
    if (backend.backend === "stub") return;
    if (firstReal < 0) firstReal = index;
    if (selected < 0 && backend.available === true) selected = index;
  });
  if (selected < 0) selected = firstReal;
  const localModelAvailable =
    selected >= 0 && asObj(backends[selected]).available === true;
  return {
    mode: online ? "online" : "degraded",
    online,
    selected_index: selected,
    local_model_available: localModelAvailable,
    local_capabilities: LOCAL_CAPABILITIES.map((name) => ({
      name,
      available: name === "local_model" ? localModelAvailable : true,
    })),
    cloud_capabilities: CLOUD_CAPABILITIES.map((name) => ({
      name,
      available: online,
    })),
  };
}

export interface OfflineStatusRequest {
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

export function dispatchOfflineStatus(
  request: OfflineStatusRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.offline_status_space_id);
  switch (request.method) {
    case "status":
      return statusPlan(params);
    default:
      return fail(
        "unknown_method",
        `unknown offline status method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as OfflineStatusRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchOfflineStatus(request),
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
