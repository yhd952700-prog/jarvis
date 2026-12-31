// Alert-sinks judgement core: the deterministic
// verdicts behind
// src/observability/alerts/sinks.py -- console
// sink always present, Apprise sink appended
// only when configured channels are truthy,
// dispatch builds sinks only when none are
// given, each sink failure Exception is logged
// and swallowed while BaseException propagates,
// base sink send raises NotImplementedError,
// console send logs severity/name/message. The
// former Python judgement is deleted; this core
// is the ONE authority. It stores nothing and
// reads nothing -- Python keeps the probes
// (ConsoleLogSink construction,
// configured_channels unpack and urls
// truthiness, AppriseSink construction, sinks
// iteration and per-sink send, logger
// warning/error argument probes, in the old
// order) as the data plane, passing typed facts
// only: truthiness booleans, outcome enums and
// probe error stages. Alert content, channel
// URLs, sink objects and exception text never
// cross IPC and are refilled locally. A core
// outage fails closed and no alert-sinks
// verdict is fabricated (the production caller
// emit_alert already persisted the alert and
// swallows dispatch Exception).
// Cold path only: alert delivery dispatch.
//
// Upstream provenance: validator judgement
// form after Paperclip (MIT, commit
// 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77)
// packages/shared/src/validators/*.
// Directory-level licence:
// packages/shared/package.json declares
// "license": "MIT", covered by the
// repository root LICENSE (MIT); no
// upstream root NOTICE, and no
// enterprise/ee/AGPL/BSL/SSPL code in
// these paths. See sidecar/NOTICE.md and
// compliance/DUAL-ENGINE-SBOM.json.
// Upstream source was not checked out or
// copied.
//
// JARVIS adaptations, registered not hidden
// (carried over from the deleted Python
// judgement): the rules are JARVIS's own
// alert-sinks contract, moved here verbatim.
// Quirks preserved: console sink is built
// before configured channels are probed;
// unconfigured channels mean console only and
// no error; one sink failure never prevents
// the others; only Exception is swallowed,
// BaseException propagates; dispatch with an
// explicit empty sink list builds nothing.
// Narrowing registered: evil sink/alert/
// logger/configured-channels hooks keep their
// Python probes locally in the old order
// (probe sequencing short-circuits exactly
// where the old code did); only typed facts
// cross, and this core selects the verdict
// and error stage for the extracted facts.
//
// Space guard layer + JSON dispatch are the
// JARVIS seam: alert-sinks judgement carries
// no Space, so it travels under the
// global_legacy envelope; a payload claiming
// a Space must claim the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class AlertSinksCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "AlertSinksCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new AlertSinksCoreError(reason, message, params);
}

type Verdict = Record<string, unknown>;
type Facts = Record<string, unknown>;

function asObj(value: unknown): Facts {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Facts)
    : {};
}

function isTrue(value: unknown): boolean {
  return value === true;
}

function errorStage(facts: Facts): string | null {
  return typeof facts.error_stage === "string" && facts.error_stage
    ? facts.error_stage
    : null;
}

function buildVerdict(facts: Facts): Verdict {
  const stage = errorStage(facts);
  if (stage) return { action: "raise_probe", stage };
  return {
    action: "build",
    include_apprise: isTrue(facts.urls_present),
  };
}

function dispatchBeginVerdict(facts: Facts): Verdict {
  const stage = errorStage(facts);
  if (stage) return { action: "raise_probe", stage };
  return isTrue(facts.sinks_missing)
    ? { action: "build" }
    : { action: "iterate" };
}

function dispatchSinkVerdict(facts: Facts): Verdict {
  const stage = errorStage(facts);
  if (stage) return { action: "raise_probe", stage };
  return facts.outcome === "exception"
    ? { action: "log_continue" }
    : { action: "continue" };
}

function consoleVerdict(facts: Facts): Verdict {
  const stage = errorStage(facts);
  if (stage) return { action: "raise_probe", stage };
  return { action: "log" };
}

function baseVerdict(facts: Facts): Verdict {
  const stage = errorStage(facts);
  if (stage) return { action: "raise_probe", stage };
  return { action: "raise_not_implemented" };
}

function gate(params: Facts): Verdict {
  switch (params.op) {
    case "build":
      return buildVerdict(params);
    case "dispatch_begin":
      return dispatchBeginVerdict(params);
    case "dispatch_sink":
      return dispatchSinkVerdict(params);
    case "console_send":
      return consoleVerdict(params);
    case "base_send":
      return baseVerdict(params);
    default:
      return fail(
        "unknown_op",
        `unknown alert sinks op: ${String(params.op)}`,
      );
  }
}

export interface AlertSinksRequest {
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

export function dispatchAlertSinks(
  request: AlertSinksRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.alert_sinks_space_id);
  switch (request.method) {
    case "alert_sinks_judgement":
      return gate(params);
    default:
      return fail(
        "unknown_method",
        `unknown alert sinks method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as AlertSinksRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchAlertSinks(request),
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
