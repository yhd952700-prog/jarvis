// Connectivity status core: the connectivity judgement
// (probe result shaping: online / method / detail-kind /
// int(elapsed_ms) latency; monitor cache freshness: not
// force, a cached result exists, and age < max_age; probe
// target choice: env host else default, int(env port or
// default) with ValueError falling back to the default
// port) as deterministic verdicts. This core stores
// nothing and reads nothing -- Python keeps the probe
// callable / TCP socket, monotonic timing, cache state,
// env values and exception text as single truth and
// passes typed facts only: has-probe / outcome-kind /
// truthiness booleans, elapsed/age/max-age float-kind
// facts, host truthiness and the int(port) conversion
// outcome. Host names, port text, exception text and
// credentials never cross IPC.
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
// src/ai/connectivity.py):
// - The rules are JARVIS's own judgement, moved here
//   verbatim so the verdict has ONE authority; the
//   Python copy is deleted. Quirks preserved: a probe
//   exception is offline with a "failed" detail kind
//   (Python renders the exception text it kept), the
//   latency is int(elapsed_ms) truncation toward zero
//   with OverflowError on infinite elapsed and
//   ValueError on NaN, a cache age exactly equal to
//   max_age is stale, a NaN age or max_age is stale,
//   and only a ValueError from int(port) falls back to
//   the default port -- any other conversion error
//   propagates by name.
// - Fact encoding is Python-side shape conversion only:
//   float values become kind/value facts, the port
//   becomes its truthiness plus int(port) outcome (the
//   raw env text never crosses), and float(max_age) in
//   the monitor constructor stays a Python shape
//   conversion whose outcome fact is judged here on
//   every status call. Custom objects with
//   side-effecting __bool__/__float__/__int__ are
//   outside the typed surface; elapsed_ms beyond the
//   safe-integer range is outside it too (a monotonic
//   probe elapsed cannot reach it).
// - Space guard layer + JSON dispatch are the JARVIS
//   seam: connectivity is process-global, so calls
//   travel under the global_legacy envelope bucket; the
//   signed envelope Space must match the params Space
//   (enforced in server.ts), and a payload claiming a
//   Space must claim the envelope Space. Sidecar
//   unavailable fails closed in Python: the call
//   raises, no online/offline verdict is fabricated,
//   and a core failure on the default TCP probe path
//   propagates instead of masquerading as offline.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class ConnectivityStatusCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;

  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "ConnectivityStatusCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new ConnectivityStatusCoreError(reason, message, params);
}

type Obj = Record<string, unknown>;

function asObj(value: unknown): Obj {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? (value as Obj)
    : {};
}

interface NumFact {
  kind: string;
  value: number | null;
}

function asNum(raw: unknown): NumFact {
  const obj = asObj(raw);
  return {
    kind: typeof obj.kind === "string" ? obj.kind : "finite",
    value: typeof obj.value === "number" ? obj.value : null,
  };
}

function numValue(fact: NumFact): number {
  if (fact.kind === "nan") return NaN;
  if (fact.kind === "inf") return Infinity;
  if (fact.kind === "-inf") return -Infinity;
  return fact.value ?? 0;
}

const DEFAULT_PORT = "443";

function probe(params: Obj): Record<string, unknown> {
  const outcome = asObj(params.outcome);
  const failed = outcome.kind === "error";
  const online = !failed && outcome.truthy === true;
  const elapsed = asNum(params.elapsed_ms);
  let latency: number | null = null;
  let error: string | null = null;
  if (elapsed.kind === "inf" || elapsed.kind === "-inf") {
    error = "OverflowError";
  } else if (elapsed.kind === "nan") {
    error = "ValueError";
  } else {
    latency = Math.trunc(elapsed.value ?? 0);
  }
  return {
    online,
    method: params.has_probe === true ? "injected" : "tcp",
    detail_kind: failed ? "failed" : online ? "reachable" : "unreachable",
    latency_ms: latency,
    error,
  };
}

function cache(params: Obj): Record<string, unknown> {
  const useCache =
    params.force !== true &&
    params.has_last === true &&
    numValue(asNum(params.age)) < numValue(asNum(params.max_age));
  return { use_cache: useCache };
}

function target(params: Obj): Record<string, unknown> {
  const port = asObj(params.port);
  let portValue: string | null = DEFAULT_PORT;
  let error: string | null = null;
  if (port.truthy === true) {
    if (typeof port.error === "string" && port.error) {
      if (port.error !== "ValueError") {
        portValue = null;
        error = port.error;
      }
    } else if (typeof port.value === "string") {
      portValue = port.value;
    }
  }
  return {
    host_from: params.host_truthy === true ? "env" : "default",
    port: portValue,
    error,
  };
}

export interface ConnectivityStatusRequest {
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

export function dispatchConnectivityStatus(
  request: ConnectivityStatusRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.connectivity_status_space_id);
  switch (request.method) {
    case "probe":
      return probe(params);
    case "cache":
      return cache(params);
    case "target":
      return target(params);
    default:
      return fail(
        "unknown_method",
        `unknown connectivity status method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as ConnectivityStatusRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchConnectivityStatus(request),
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
