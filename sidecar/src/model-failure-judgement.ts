// Model failure description judgement core: the
// user-facing class for a model failure (quota
// first, then invalid key, then timeout, then
// rate limit, then not configured, else unknown)
// with its next-step advice, and the retry advice
// for failed tasks (transient marker hit vs
// fix-configuration-first), as deterministic
// plans. This core stores nothing and reads
// nothing -- Python keeps the marker catalogues
// and the error text and passes typed facts only:
// one hit boolean per failure class, one
// transient hit boolean, and a text-conversion
// error outcome. The error text never crosses
// IPC (it may carry key/quota detail). A
// text-conversion error replays before any class
// judgement, exactly like the deleted Python
// chain converted the error to text first.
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
// in src/ai/llm_support.py describe_model_failure
// / _retry_advice): the rules are JARVIS's own
// judgement, moved here verbatim so model failure
// description has ONE authority; the Python copy
// is deleted. Priority order is judgement, not
// data layout: quota before key before timeout
// before rate limit before not configured, labels
// and advice verbatim, unknown fallback verbatim.
// Sidecar unavailable fails closed in Python: no
// failure label is fabricated.
//
// Space guard layer + JSON dispatch are the JARVIS
// seam: model failure description is owner-global
// and travels under the global_legacy envelope; a
// payload claiming a Space must claim the
// envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class ModelFailureCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;

  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "ModelFailureCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new ModelFailureCoreError(reason, message, params);
}

type Obj = Record<string, unknown>;

function asObj(value: unknown): Obj {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? (value as Obj)
    : {};
}

const CLASSES: Array<[string, string, string]> = [
  ["quota", "额度不足", "请充值或换用有额度的模型后重试。"],
  ["key", "密钥无效", "请到「设置 → 模型与 Key」更新密钥后重试。"],
  ["timeout", "调用超时", "这通常是临时故障，请稍后重试。"],
  ["rate_limit", "请求被限流", "请稍后重试；持续限流请降低并发或更换模型。"],
  [
    "not_configured",
    "模型未配置",
    "请先到「设置 → 模型与 Key」配置并启用一个真实模型。",
  ],
];

function describePlan(params: Obj): Record<string, unknown> {
  if (params.text_error === true) {
    return { source: "error", fact: "text" };
  }
  const hits = asObj(params.hits);
  for (const [key, label, advice] of CLASSES) {
    if (hits[key] === true) {
      return { source: "judged", label, advice };
    }
  }
  return {
    source: "judged",
    label: "原因未知",
    advice: "请检查模型配置与网络后重试，或补充更明确的需求。",
  };
}

function retryAdvicePlan(params: Obj): Record<string, unknown> {
  if (params.text_error === true) {
    return { source: "error", fact: "text" };
  }
  if (params.transient_hit === true) {
    return {
      source: "judged",
      advice: "这类错误通常是临时故障，建议直接重试失败的任务。",
    };
  }
  return {
    source: "judged",
    advice: "这类错误需要先修正配置或目标描述，直接重试大概率仍会失败。",
  };
}

export interface ModelFailureRequest {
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

export function dispatchModelFailure(
  request: ModelFailureRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.model_failure_space_id);
  switch (request.method) {
    case "describe":
      return describePlan(params);
    case "retry_advice":
      return retryAdvicePlan(params);
    default:
      return fail(
        "unknown_method",
        `unknown model failure method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as ModelFailureRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchModelFailure(request),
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
