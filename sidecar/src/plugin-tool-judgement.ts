// Plugin-tool judgement core: the deterministic
// verdicts behind the seven plugin utility
// wrappers in src/ai/tools/plugin_tools.py --
// base64_text, hash_text, convert_units,
// timezone_time, generate_uuid, roman_numeral and
// make_slug: fallback selection forms, operation /
// algorithm dispatch and allowlist gates, empty
// body/unit/time gates, float/int conversion
// gates, the UUID version allowlist and generate
// failure form, and the slug max_length gate. The
// former Python judgement is deleted; this core
// is the ONE authority. It stores nothing and
// reads nothing -- Python keeps the probes
// (truthiness, strip/lower, equality, int/float
// coercion, in the old order, staged so a failing
// gate never probes later operands), the plugin
// load/execution and JSON dumping as the data
// plane, passing typed facts only (probe
// booleans, equality-probe outcomes, numeric
// decimal strings, probe error kind/source); the
// text, title, unit and timezone strings never
// cross, and error text is refilled locally from
// the verdict returned here. A probe exception is
// re-raised locally from the source this core
// selects in the old evaluation order. A core
// outage fails closed and no plugin-tool verdict
// is fabricated. Cold path only: a few judgements
// per tool call, never a per-row loop.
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
// judgement): the rules are JARVIS's own plugin
// tool contract, moved here verbatim. Quirks
// preserved: every wrapper loads its plugin
// before any argument is probed, so a plugin load
// failure precedes every gate; body/unit/time
// fallbacks probe the primary first and the
// keyword only when the primary is falsy;
// operation/algorithm fall back to the literal
// default only when falsy, then strip/lower;
// base64 probes encode equality before decode
// equality and never probes decode when encode
// matches; the hash allowlist equality probes
// stop at the first match (tuple-contains order
// md5/sha1/sha256/sha512); convert probes both
// unit selections before the missing gate and
// the destination missing-probe only when the
// source is present; timezone now-branch never
// probes the time body and the convert branch
// probes from/to fallbacks only after the body
// gate passes; UUID int coercion failure and
// allowlist failure share one error form, and a
// generate failure (including stringifying its
// result) is the failure form, never a raise;
// roman from-branch stringifies and strips the
// selected body, the to-branch takes value unless
// it is None; slug stringifies/strips the
// selected title before the empty gate and probes
// separator/case only after max_length passes.
// Narrowing registered: non-standard operands
// (evil truthiness/strip/lower/equality/int/float
// probes) keep their Python probes locally in the
// old order and this core selects the error
// source / verdict form for the extracted facts;
// coercion itself is a Python probe, the gate
// decision is here. The UUID version is an exact
// int after coercion, so its allowlist compares
// the decimal string here.
//
// Space guard layer + JSON dispatch are the
// JARVIS seam: judgement travels under the
// global_legacy envelope (tool operation rules
// are owner-global and no Space data crosses);
// a payload claiming a Space must claim the
// envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class PluginToolCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "PluginToolCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new PluginToolCoreError(reason, message, params);
}

type Verdict = Record<string, unknown>;

function asObj(value: unknown): Record<string, unknown> {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : {};
}

function raiseSource(source: unknown): Verdict {
  return { action: "raise", source: String(source) };
}

function probeError(
  params: Record<string, unknown>,
  failAction: string,
): Verdict | null {
  if (params.error_source) return raiseSource(params.error_source);
  if (params.error_kind === "raise") {
    return raiseSource(params.error_probe ?? "probe");
  }
  if (params.error_kind === "fail") return { action: failAction };
  return null;
}

// primary or keyword or empty, probed in that order.
function selectForm(
  params: Record<string, unknown>,
  primary: string,
  keyword: string,
  forms: [string, string, string],
): string {
  if (params[primary] === true) return forms[0];
  if (params[keyword] === true) return forms[1];
  return forms[2];
}

function base64Op(params: Record<string, unknown>): Verdict {
  const body_form = selectForm(params, "text_truthy", "kw_truthy", [
    "text",
    "kw",
    "empty",
  ]);
  if (params.error_source) {
    return { ...raiseSource(params.error_source), body_form };
  }
  return params.encode_eq === true
    ? { action: "encode", body_form }
    : { action: "need_decode", body_form };
}

function base64Decode(params: Record<string, unknown>): Verdict {
  if (params.error_source) return raiseSource(params.error_source);
  return params.decode_eq === true
    ? { action: "decode" }
    : { action: "fail_op" };
}

function hashGate(params: Record<string, unknown>): Verdict {
  const body_form = selectForm(params, "text_truthy", "kw_truthy", [
    "text",
    "kw",
    "empty",
  ]);
  if (params.error_source) {
    return { ...raiseSource(params.error_source), body_form };
  }
  const eq = Array.isArray(params.algo_eq) ? params.algo_eq : [];
  return eq.some((value) => value === true)
    ? { action: "proceed", body_form }
    : { action: "fail_algo", body_form };
}

function convertGate(params: Record<string, unknown>): Verdict {
  const src_form = selectForm(params, "src_truthy", "kw_src_truthy", [
    "given",
    "kw",
    "empty",
  ]);
  const dst_form = selectForm(params, "dst_truthy", "kw_dst_truthy", [
    "given",
    "kw",
    "empty",
  ]);
  if (params.error_source) {
    return { ...raiseSource(params.error_source), src_form, dst_form };
  }
  return params.src_missing === true || params.dst_missing === true
    ? { action: "fail_units", src_form, dst_form }
    : { action: "proceed", src_form, dst_form };
}

function convertValue(params: Record<string, unknown>): Verdict {
  const err = probeError(params, "fail_value");
  if (err) return err;
  return { action: "proceed", value: String(params.value_text ?? "") };
}

function timezoneOp(params: Record<string, unknown>): Verdict {
  if (params.error_source) return raiseSource(params.error_source);
  return params.now_eq === true
    ? { action: "now" }
    : { action: "convert" };
}

function timezoneNow(params: Record<string, unknown>): Verdict {
  const tz_form = selectForm(params, "to_truthy", "kw_truthy", [
    "given",
    "kw",
    "default",
  ]);
  if (params.error_source) {
    return { ...raiseSource(params.error_source), tz_form };
  }
  return { action: "proceed", tz_form };
}

function timezoneBody(params: Record<string, unknown>): Verdict {
  const body_form = selectForm(params, "time_truthy", "kw_truthy", [
    "given",
    "kw",
    "empty",
  ]);
  if (params.error_source) {
    return { ...raiseSource(params.error_source), body_form };
  }
  return params.body_missing === true
    ? { action: "fail_time", body_form }
    : { action: "proceed", body_form };
}

function timezoneArgs(params: Record<string, unknown>): Verdict {
  const from_form = params.from_truthy === true ? "given" : "default";
  const to_form = params.to_truthy === true ? "given" : "default";
  if (params.error_source) {
    return { ...raiseSource(params.error_source), from_form, to_form };
  }
  return { action: "proceed", from_form, to_form };
}

const UUID_VERSIONS = new Set(["1", "3", "4", "5", "7"]);

function uuidGate(params: Record<string, unknown>): Verdict {
  const err = probeError(params, "fail_version");
  if (err) return err;
  const version = String(params.version_text ?? "");
  return UUID_VERSIONS.has(version)
    ? { action: "proceed", version }
    : { action: "fail_version" };
}

function uuidResult(params: Record<string, unknown>): Verdict {
  return params.failed === true
    ? { action: "fail_generate" }
    : { action: "proceed" };
}

function romanOp(params: Record<string, unknown>): Verdict {
  if (params.error_source) return raiseSource(params.error_source);
  return params.from_eq === true
    ? { action: "from_roman" }
    : { action: "to_roman" };
}

function romanBody(params: Record<string, unknown>): Verdict {
  const body_form = selectForm(params, "value_truthy", "kw_truthy", [
    "value",
    "kw",
    "empty",
  ]);
  if (params.error_source) {
    return { ...raiseSource(params.error_source), body_form };
  }
  return params.body_nonempty === true
    ? { action: "proceed", body_form }
    : { action: "fail_value", body_form };
}

function romanValue(params: Record<string, unknown>): Verdict {
  const err = probeError(params, "fail_value");
  if (err) return err;
  return { action: "proceed", value: String(params.value_text ?? "") };
}

function slugBody(params: Record<string, unknown>): Verdict {
  const body_form = selectForm(params, "text_truthy", "kw_truthy", [
    "text",
    "kw",
    "empty",
  ]);
  if (params.error_source) {
    return { ...raiseSource(params.error_source), body_form };
  }
  return params.body_nonempty === true
    ? { action: "proceed", body_form }
    : { action: "fail_text", body_form };
}

function slugLimit(params: Record<string, unknown>): Verdict {
  const err = probeError(params, "fail_limit");
  if (err) return err;
  return params.limit_present === true
    ? { action: "proceed", limit: String(params.limit_text ?? "") }
    : { action: "proceed", limit: null };
}

export interface PluginToolRequest {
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

export function dispatchPluginTool(
  request: PluginToolRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.plugin_tool_space_id);
  switch (request.method) {
    case "plugin_tool_judgement":
      switch (params.phase) {
        case "base64_op":
          return base64Op(params);
        case "base64_decode":
          return base64Decode(params);
        case "hash_gate":
          return hashGate(params);
        case "convert_gate":
          return convertGate(params);
        case "convert_value":
          return convertValue(params);
        case "timezone_op":
          return timezoneOp(params);
        case "timezone_now":
          return timezoneNow(params);
        case "timezone_body":
          return timezoneBody(params);
        case "timezone_args":
          return timezoneArgs(params);
        case "uuid_gate":
          return uuidGate(params);
        case "uuid_result":
          return uuidResult(params);
        case "roman_op":
          return romanOp(params);
        case "roman_body":
          return romanBody(params);
        case "roman_value":
          return romanValue(params);
        case "slug_body":
          return slugBody(params);
        case "slug_limit":
          return slugLimit(params);
        default:
          return fail(
            "bad_phase",
            `unknown plugin tool phase: ${String(params.phase)}`,
          );
      }
    default:
      return fail(
        "unknown_method",
        `unknown plugin tool method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as PluginToolRequest;
    process.stdout.write(
      JSON.stringify({ ok: true, result: dispatchPluginTool(request) }),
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
