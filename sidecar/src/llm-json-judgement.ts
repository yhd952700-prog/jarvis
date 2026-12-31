// Llm json judgement core: the deterministic
// verdicts behind the LLM malformed-JSON repair
// surface (src/common/llm_json.py) -- input
// type/empty gate, 1MB length cap gate, code
// fence stripping order, json-repair import
// order, array-first opener order, repaired
// result list/dict acceptance gate, and the
// three ValueError message selections. This core
// stores nothing and reads nothing -- Python
// keeps the text probes and the json-repair
// repair algorithm (mature library authority,
// unchanged), passing typed facts only (probe
// outcomes, length, opener index, result acceptance);
// model text and repaired values never cross IPC
// and are refilled locally, and a probe
// exception is re-raised locally from the source
// this core selects in the old evaluation order.
// Cold path (goal decomposition / model reply
// parsing); a core outage fails closed and no
// verdict is fabricated.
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
// (carried over from the deleted Python judgement
// in src/common/llm_json.py): the rules are
// JARVIS's own judgement, moved here verbatim so
// llm json judgement has ONE authority; the
// Python copy is deleted. Quirks preserved: the
// empty gate runs before the length cap (huge
// whitespace reports no-content); strip is probed
// twice (gate, then fence surface); the fence
// tail check runs even without a newline after
// the opening fence; rstrip is probed twice when
// the closing fence is present; the repair import
// runs before the opener scan (import failure
// beats no-JSON); array opener is tried before
// object opener wherever each appears; a repair
// exception propagates instead of trying the
// next opener; a scalar repair result falls
// through to the next opener.
//
// Space guard layer + JSON dispatch are the
// JARVIS seam: judgement travels under the
// global_legacy envelope (the model-reply surface
// is owner-global at this seam); a payload
// claiming a Space must claim the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class LlmJsonCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "LlmJsonCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new LlmJsonCoreError(reason, message, params);
}

function asObj(value: unknown): Record<string, unknown> {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : {};
}

function asBool(value: unknown): boolean {
  return value === true;
}

function raiseSource(source: string): Record<string, unknown> {
  return { action: "raise", source };
}

const MAX_CHARS = 1_000_000n;
const OPENERS = ["[", "{"];

function inputGateOp(
  params: Record<string, unknown>,
): Record<string, unknown> {
  if (asBool(params.isinstance_error)) {
    return raiseSource("isinstance");
  }
  if (!asBool(params.is_str)) {
    return { action: "raise_no_content", message: "模型没有返回内容" };
  }
  if (asBool(params.strip_error)) return raiseSource("input_strip");
  if (asBool(params.strip_empty)) {
    return { action: "raise_no_content", message: "模型没有返回内容" };
  }
  return { action: "probe_length" };
}

function lengthGateOp(
  params: Record<string, unknown>,
): Record<string, unknown> {
  if (asBool(params.length_error)) return raiseSource("length");
  let length: bigint;
  try {
    length = BigInt(String(params.length_str));
  } catch {
    return fail("bad_length", "length_str must be a decimal integer");
  }
  if (length > MAX_CHARS) {
    return {
      action: "raise_too_long",
      message: "模型输出过长，拒绝修复解析",
    };
  }
  return { action: "probe_strip" };
}

function stripGateOp(
  params: Record<string, unknown>,
): Record<string, unknown> {
  if (asBool(params.strip_error)) return raiseSource("strip");
  return { action: "probe_fence" };
}

function fenceGateOp(
  params: Record<string, unknown>,
): Record<string, unknown> {
  if (asBool(params.startswith_error)) {
    return raiseSource("startswith");
  }
  if (!asBool(params.starts_fence)) return { action: "probe_import" };
  if (asBool(params.find_error)) return raiseSource("fence_find");
  if (asBool(params.eq_error)) return raiseSource("fence_eq");
  if (asBool(params.newline_is_minus_one)) {
    return { action: "probe_tail" };
  }
  return { action: "slice_head" };
}

function headSliceOp(
  params: Record<string, unknown>,
): Record<string, unknown> {
  if (asBool(params.slice_error)) return raiseSource("head_slice");
  return { action: "probe_tail" };
}

function tailGateOp(
  params: Record<string, unknown>,
): Record<string, unknown> {
  if (asBool(params.rstrip_error)) return raiseSource("rstrip");
  if (asBool(params.endswith_error)) return raiseSource("endswith");
  if (asBool(params.ends_fence)) return { action: "slice_tail" };
  return { action: "probe_import" };
}

function tailSliceOp(
  params: Record<string, unknown>,
): Record<string, unknown> {
  if (asBool(params.rstrip_error)) return raiseSource("tail_rstrip");
  if (asBool(params.slice_error)) return raiseSource("tail_slice");
  return { action: "probe_import" };
}

function importGateOp(
  params: Record<string, unknown>,
): Record<string, unknown> {
  if (asBool(params.import_error)) return raiseSource("import");
  return { action: "opener", opener: OPENERS[0], opener_index: 0 };
}

function nextOpener(index: number): Record<string, unknown> {
  if (index + 1 < OPENERS.length) {
    return {
      action: "opener",
      opener: OPENERS[index + 1],
      opener_index: index + 1,
    };
  }
  return { action: "raise_not_json", message: "模型输出不是合法 JSON" };
}

function openerIndex(params: Record<string, unknown>): number {
  const index = params.opener_index;
  if (index !== 0 && index !== 1) {
    return fail("bad_opener_index", "opener_index must be 0 or 1");
  }
  return index;
}

function openerFindOp(
  params: Record<string, unknown>,
): Record<string, unknown> {
  const index = openerIndex(params);
  if (asBool(params.find_error)) return raiseSource("opener_find");
  if (asBool(params.eq_error)) return raiseSource("opener_eq");
  if (asBool(params.index_is_minus_one)) return nextOpener(index);
  return { action: "repair" };
}

function repairOutcomeOp(
  params: Record<string, unknown>,
): Record<string, unknown> {
  const index = openerIndex(params);
  if (asBool(params.slice_error)) return raiseSource("repair_slice");
  if (asBool(params.loads_error)) return raiseSource("repair_loads");
  if (asBool(params.isinstance_error)) {
    return raiseSource("result_isinstance");
  }
  if (asBool(params.result_accepted)) {
    return { action: "accept" };
  }
  return nextOpener(index);
}

export interface LlmJsonRequest {
  space_id: string;
  method: string;
  params: Record<string, unknown>;
}

function guardSpace(envelopeSpace: string, claimed: unknown): void {
  if (claimed === undefined || claimed === null || claimed === "") return;
  if (String(claimed).trim() !== envelopeSpace) {
    fail("space_mismatch", "payload space does not match envelope space");
  }
}

export function dispatchLlmJson(
  request: LlmJsonRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.llm_json_space_id);
  switch (request.method) {
    case "input_gate":
      return inputGateOp(params);
    case "length_gate":
      return lengthGateOp(params);
    case "strip_gate":
      return stripGateOp(params);
    case "fence_gate":
      return fenceGateOp(params);
    case "head_slice":
      return headSliceOp(params);
    case "tail_gate":
      return tailGateOp(params);
    case "tail_slice":
      return tailSliceOp(params);
    case "import_gate":
      return importGateOp(params);
    case "opener_find":
      return openerFindOp(params);
    case "repair_outcome":
      return repairOutcomeOp(params);
    default:
      return fail(
        "unknown_method",
        `unknown llm-json method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as LlmJsonRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchLlmJson(request),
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
