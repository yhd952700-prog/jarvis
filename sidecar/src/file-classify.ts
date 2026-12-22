// File classification judgement core: the rule
// group for a file (invoice keyword group first,
// then contract keyword group, then extension
// groups image/sheet/document/audio/video/archive
// in catalogue order, else other) as a
// deterministic plan. This core stores nothing
// and reads nothing -- Python keeps the keyword
// and extension catalogues and the file name /
// path hint and passes typed facts only: one hit
// boolean per keyword group, one hit boolean per
// extension group, and a lowered-name error
// outcome. The file name and path never cross
// IPC. A lowered-name conversion error replays
// only when both keyword groups miss, exactly
// like the deleted Python chain short-circuited
// before computing the lowered name.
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
// in src/gateway/a2b.py classify_file): the rules
// are JARVIS's own judgement, moved here verbatim
// so file classification has ONE authority; the
// Python copy is deleted. Priority order is
// judgement, not data layout: keyword groups
// before extension groups, invoice before
// contract, extension groups in catalogue order,
// reason strings naming the group's first
// keyword/extension. Sidecar unavailable fails
// closed in Python: no classification verdict is
// fabricated.
//
// Space guard layer + JSON dispatch are the JARVIS
// seam: file classification is owner-global (the
// gateway owns the owner gate) and travels under
// the global_legacy envelope; a payload claiming
// a Space must claim the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class FileClassifyCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;

  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "FileClassifyCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new FileClassifyCoreError(reason, message, params);
}

type Obj = Record<string, unknown>;

function asObj(value: unknown): Obj {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? (value as Obj)
    : {};
}

function judged(group: string, reason: string): Record<string, unknown> {
  return { source: "judged", group, method: "rule", reason };
}

const KEYWORD_GROUPS: Array<[string, string]> = [
  ["invoice", "发票"],
  ["contract", "合同"],
];

const EXTENSION_GROUPS: Array<[string, string, string]> = [
  ["image", "图片", ".png"],
  ["sheet", "表格", ".xls"],
  ["document", "文档", ".doc"],
  ["audio", "音频", ".mp3"],
  ["video", "视频", ".mp4"],
  ["archive", "压缩包", ".zip"],
];

function classifyPlan(params: Obj): Record<string, unknown> {
  const keywordHits = asObj(params.keyword_hits);
  for (const [key, group] of KEYWORD_GROUPS) {
    if (keywordHits[key] === true) {
      return judged(
        group,
        `文件名/路径里有${group}相关的词，按规则分的。`,
      );
    }
  }
  if (params.lowered_error === true) {
    return { source: "error", fact: "lowered" };
  }
  const extensionHits = asObj(params.extension_hits);
  for (const [key, group, firstExt] of EXTENSION_GROUPS) {
    if (extensionHits[key] === true) {
      return judged(
        group,
        `扩展名是 ${firstExt} 这一类，按规则分的。`,
      );
    }
  }
  return judged("其他", "没匹配上任何规则，先放“其他”。");
}

export interface FileClassifyRequest {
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

export function dispatchFileClassify(
  request: FileClassifyRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.file_classify_space_id);
  switch (request.method) {
    case "classify":
      return classifyPlan(params);
    default:
      return fail(
        "unknown_method",
        `unknown file classify method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as FileClassifyRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchFileClassify(request),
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
