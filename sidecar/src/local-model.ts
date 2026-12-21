// Local model core: the local small-model backend
// availability judgement (stub test-double always
// available; llama_cpp engine-missing / model-missing /
// available tiering; ollama probe-state -> tier mapping
// with daemon-unreachable fallback; status total tier
// available > installed-no-model > engine-missing with
// the ready flag; default-backend pick = first available
// real backend; generate routing empty-prompt / explicit
// backend / unknown-backend / no-local-model verdicts)
// as deterministic verdicts. This core stores nothing
// and reads nothing -- Python keeps the package/file
// probes, the ollama daemon probe, model path/name,
// prompt text, probe message text and all execution
// (load / unload / generate) as single truth and passes
// typed facts only: presence booleans, the probe-state
// enum string and the requested backend name. Model
// paths, model names, prompt content and credentials
// never cross IPC.
//
// Upstream provenance: validator judgement form after
// Paperclip (MIT, commit
// 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77)
// packages/shared/src/validators/*. Directory-level
// licence: packages/shared/package.json declares
// "license": "MIT", covered by the repository root
// LICENSE (MIT); no upstream root NOTICE, and no
// enterprise/ee/AGPL/BSL/SSPL paths. See
// sidecar/NOTICE.md and compliance/DUAL-ENGINE-SBOM.json.
//
// JARVIS adaptations, registered not hidden (carried
// over from the deleted Python judgement in
// src/ai/local_model.py): the rules are JARVIS's own
// judgement, moved here verbatim so local-model
// availability has ONE authority; the Python copy is
// deleted. Quirks preserved: the stub is listed first
// and always available but never counts as a real
// backend and is never picked by default; llama_cpp
// checks the package before the model file; an unknown
// ollama probe state tiers daemon_unreachable (which
// does NOT lift the status tier to installed_no_model,
// unlike model_missing / no_model_pulled /
// daemon_not_running); ollama model source is the first
// probed model when the probe listed any, else the
// configured model; generate routing checks the empty
// prompt before the backend, an explicit unknown
// backend is refused even when no real backend exists,
// and a falsy requested backend means "pick the first
// available real backend or refuse" -- the route verdict
// asks Python for the pick (needs_pick) so the explicit
// path never probes the daemon, exactly as before.
//
// Space guard layer + JSON dispatch are the JARVIS seam:
// local-model availability is process-global judgement
// over already-read facts, so calls travel under the
// global_legacy envelope bucket; the signed envelope
// Space must match the params Space (enforced in
// server.ts), and a payload claiming a Space must claim
// the envelope Space. Sidecar unavailable fails closed
// in Python: the call raises, no availability verdict
// is fabricated and the stub is never silently
// substituted for a real model.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class LocalModelCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;

  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "LocalModelCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new LocalModelCoreError(reason, message, params);
}

type Obj = Record<string, unknown>;

function asObj(value: unknown): Obj {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? (value as Obj)
    : {};
}

const OLLAMA_TIER_BY_STATE: Record<string, string> = {
  available: "available",
  running_no_model: "no_model_pulled",
  installed_not_running: "daemon_not_running",
  not_installed: "engine_missing",
};

const INSTALLED_TIERS = new Set([
  "model_missing",
  "no_model_pulled",
  "daemon_not_running",
]);

const KNOWN_BACKENDS = new Set(["stub", "ollama", "llama_cpp"]);

function assessVerdict(params: Obj): Obj {
  const backends: Obj[] = [
    {
      backend: "stub",
      tier: "test_double",
      available: true,
      model_source: "stub_echo",
      detail_kind: "stub_detail",
    },
  ];
  if (params.llama_spec_present !== true) {
    backends.push({
      backend: "llama_cpp",
      tier: "engine_missing",
      available: false,
      model_source: "none",
      detail_kind: "llama_engine_missing",
    });
  } else if (params.llama_model_file_present !== true) {
    backends.push({
      backend: "llama_cpp",
      tier: "model_missing",
      available: false,
      model_source: "none",
      detail_kind: "llama_model_missing",
    });
  } else {
    backends.push({
      backend: "llama_cpp",
      tier: "available",
      available: true,
      model_source: "llama_path",
      detail_kind: "llama_available",
    });
  }
  if (params.ollama_probe_ok !== true) {
    backends.push({
      backend: "ollama",
      tier: "daemon_unreachable",
      available: false,
      model_source: "none",
      detail_kind: "ollama_probe_failed",
    });
  } else {
    const state =
      typeof params.ollama_state === "string" ? params.ollama_state : "";
    backends.push({
      backend: "ollama",
      tier: OLLAMA_TIER_BY_STATE[state] ?? "daemon_unreachable",
      available: state === "available",
      model_source:
        params.ollama_has_models === true ? "probe_first" : "configured",
      detail_kind: "ollama_probe_message",
    });
  }
  const real = backends.filter((b) => b.backend !== "stub");
  const ready = real.some((b) => b.available === true);
  const statusTier = ready
    ? "available"
    : real.some((b) => INSTALLED_TIERS.has(b.tier as string))
      ? "installed_no_model"
      : "engine_missing";
  const picked = real.find((b) => b.available === true);
  return {
    backends,
    ready,
    status_tier: statusTier,
    pick: picked ? (picked.backend as string) : null,
  };
}

function routeVerdict(params: Obj): Obj {
  if (params.prompt_empty === true) {
    return { chosen: null, error_code: "empty_prompt", needs_pick: false };
  }
  const requested =
    typeof params.requested_backend === "string"
      ? params.requested_backend
      : "";
  if (requested || params.requested_non_string === true) {
    if (params.requested_non_string === true || !KNOWN_BACKENDS.has(requested)) {
      return {
        chosen: null,
        error_code: "unknown_backend",
        needs_pick: false,
      };
    }
    return { chosen: requested, error_code: null, needs_pick: false };
  }
  if (params.pick_computed !== true) {
    return { chosen: null, error_code: null, needs_pick: true };
  }
  const pick =
    typeof params.pick_backend === "string" ? params.pick_backend : "";
  if (!pick) {
    return { chosen: null, error_code: "no_local_model", needs_pick: false };
  }
  return { chosen: pick, error_code: null, needs_pick: false };
}

export interface LocalModelRequest {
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

export function dispatchLocalModel(
  request: LocalModelRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.local_model_space_id);
  switch (request.method) {
    case "assess":
      return assessVerdict(params);
    case "route":
      return routeVerdict(params);
    default:
      return fail(
        "unknown_method",
        `unknown local model method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as LocalModelRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchLocalModel(request),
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
