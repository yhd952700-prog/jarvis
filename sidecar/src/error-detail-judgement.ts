// Error-detail judgement core: deterministic
// outbound exception-message gate behind
// src/common/error_detail.py -- a business
// message passes through only when its whole
// shape is safe (1-200 code points, every
// character in the safe classes); otherwise a
// constant fallback selected by error code.
// Former Python judgement deleted; this core
// is ONE authority. Python keeps probes only
// (per-character class codes); the exception
// text itself never crosses IPC. An
// unavailable core is read by the caller as
// the generic fallback (fail closed), never
// as a fabricated pass-through. Production
// caller: gateway/knowledge_enterprise.
// Validator form after Paperclip MIT
// 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77
// packages/shared/src/validators/*; no
// enterprise/ee paths; upstream not copied.
import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class ErrorDetailCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(reason: string, message: string,
    params: Record<string, unknown> = {}) {
    super(message);
    this.name = "ErrorDetailCoreError";
    this.reason = reason;
    this.params = params;
  }
}
function fail(reason: string, message: string,
  params: Record<string, unknown> = {}): never {
  throw new ErrorDetailCoreError(reason, message, params);
}
type Facts = Record<string, unknown>;
function asObj(v: unknown): Facts {
  return v && typeof v === "object" && !Array.isArray(v)
    ? (v as Facts) : {};
}
function invalid(): never {
  return fail("invalid_facts",
    "error detail facts carry no verdict");
}

// Character classes probed in Python:
// 0 other / 1 CJK U+4E00-U+9FFF /
// 2 ASCII letter or digit /
// 3 allowed punctuation or space.
const SAFE_CLASSES = new Set([1, 2, 3]);
const MAX_MESSAGE_LENGTH = 200;
const FALLBACK_BY_CODE: Record<string, string> = {
  not_found: "文档不存在或无权访问",
  invalid_request: "请求参数不正确",
  conflict: "操作冲突，请刷新后重试",
  storage_full: "磁盘空间不足",
  storage_unavailable: "存储暂时不可用",
  file_not_stored: "文件未能保存",
  unsupported_file_type: "不支持的文件类型",
  extraction_failed: "文件内容提取失败",
  low_quality_extraction: "文件内容提取质量不足",
  knowledge_error: "知识库操作失败",
};
const GENERIC_FALLBACK = "服务内部错误";

function selectGate(f: Facts): Record<string, unknown> {
  const raw = f["classes"];
  if (!Array.isArray(raw)) return invalid();
  const classes = raw.map((item) => {
    if (typeof item !== "number" ||
        !Number.isInteger(item)) return invalid();
    return item;
  });
  const code = typeof f["code"] === "string" ? f["code"] : "";
  const safe = classes.length >= 1 &&
    classes.length <= MAX_MESSAGE_LENGTH &&
    classes.every((c) => SAFE_CLASSES.has(c));
  if (safe) return { action: "passthrough" };
  return {
    action: "fallback",
    fallback: FALLBACK_BY_CODE[code] ?? GENERIC_FALLBACK,
  };
}

export interface ErrorDetailRequest {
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
const METHODS = new Set(["select"]);
export function dispatchErrorDetail(
  request: ErrorDetailRequest,
): Record<string, unknown> {
  const envelope =
    typeof request.space_id === "string"
      ? request.space_id.trim() : "";
  if (!envelope) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelope, params.space_id);
  guardSpace(envelope, params.error_detail_space_id);
  if (typeof request.method !== "string" ||
      !METHODS.has(request.method)) {
    return fail("unknown_method",
      `unknown error detail method: ${String(request.method)}`);
  }
  return selectGate(params);
}
const invokedPath = process.argv[1];
if (invokedPath &&
    import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8")) as ErrorDetailRequest;
    process.stdout.write(JSON.stringify(
      { ok: true, result: dispatchErrorDetail(request) }));
  } catch (error) {
    const err = error as Error & {
      reason?: string; params?: Record<string, unknown> };
    process.stdout.write(JSON.stringify({ ok: false,
      error: { name: err.name, message: err.message,
        reason: err.reason, params: err.params } }));
    process.exitCode = 1;
  }
}
