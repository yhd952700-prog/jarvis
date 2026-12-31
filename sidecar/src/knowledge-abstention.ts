// Knowledge relevance-abstention judgement core: given the live
// embedder identity, any pinned thresholds and the raw calibration
// environment values, judge which abstention thresholds apply
// (calibrated profile, operator declaration, explicit pin, or the
// lenient uncalibrated gate) with the exact calibration metadata;
// given candidate chunk similarities and the lexical facts, judge
// confident vs no_relevant (absolute floor, cross-document gap,
// strong match, lexical rescue margin, degenerate zero vectors)
// with the exact verdict shape. Deterministic judgement only: this
// core reads no environment, embeds nothing and searches nothing --
// Python keeps env shape extraction, embedding, vector/FTS search
// and hit assembly as single truth and applies the verdict. Chunk
// ids and scores cross the IPC boundary, never chunk content.
//
// Upstream provenance: validator judgement form after Paperclip
// (MIT, commit 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77)
// packages/shared/src/validators/*. Directory-level licence:
// packages/shared/package.json declares "license": "MIT", covered
// by the repository root LICENSE (MIT); no upstream root NOTICE,
// and no enterprise/ee/AGPL/BSL/SSPL code in these paths. See
// sidecar/NOTICE.md and compliance/DUAL-ENGINE-SBOM.json.
//
// JARVIS adaptations, registered not hidden (carried over from the
// deleted Python judgement in src/knowledge/abstention.py):
// - The calibrated profiles (hashing 0.08/0.05/0.85, mock,
//   ollama:nomic-embed-text 0.65/0.05/0.85,
//   local:bge-small-zh-v1.5 0.45/0.05/0.85), the uncalibrated
//   lenient gate (-1.0/0.0/0.85), the declaration completeness rule,
//   the floor/gap/strong/lexical/degenerate decision rule, the
//   reason vocabulary, the calibration reason texts and the
//   4-decimal half-even rounding are JARVIS's own measured
//   judgement, moved here verbatim so abstention judgement has ONE
//   authority; the Python copy is deleted.
// - Environment values cross as raw strings (or null when unset)
//   and are parsed with Python float() semantics here, so a
//   malformed threshold still falls back exactly as before.
// - Space guard layer + JSON dispatch are the JARVIS seam (Space
//   added last per Hughes ruling): the signed envelope Space must
//   match the params Space (enforced in server.ts), and a payload
//   claiming a Space must claim the envelope Space. Knowledge
//   search travels under its bound Space when scoped, else the
//   global_legacy bucket, which grants nothing. Sidecar
//   unavailable fails closed in Python: the search raises -- no
//   confident/no_relevant verdict is ever fabricated.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export const GLOBAL_SPACE = "global_legacy";
export const STATUS_OK = "ok";
export const NO_RELEVANT = "no_relevant";

export class KnowledgeAbstentionError extends Error {
  reason: string;

  constructor(reason: string, message: string) {
    super(message);
    this.name = "KnowledgeAbstentionError";
    this.reason = reason;
  }
}

function fail(reason: string, message: string): never {
  throw new KnowledgeAbstentionError(reason, message);
}

type Obj = Record<string, unknown>;

function asObj(value: unknown): Obj {
  return typeof value === "object" && value !== null && !Array.isArray(value)
    ? (value as Obj)
    : {};
}

export interface AbstentionConfig {
  min_top_similarity: number;
  min_top_gap: number;
  strong_match_similarity: number;
}

const UNCALIBRATED: AbstentionConfig = {
  min_top_similarity: -1.0,
  min_top_gap: 0.0,
  strong_match_similarity: 0.85,
};

const CALIBRATED_PROFILES: Record<string, AbstentionConfig> = {
  "hashing:sha256-bigram-512": {
    min_top_similarity: 0.08,
    min_top_gap: 0.05,
    strong_match_similarity: 0.85,
  },
  mock: {
    min_top_similarity: 0.08,
    min_top_gap: 0.05,
    strong_match_similarity: 0.85,
  },
  "ollama:nomic-embed-text": {
    min_top_similarity: 0.65,
    min_top_gap: 0.05,
    strong_match_similarity: 0.85,
  },
  "local:bge-small-zh-v1.5": {
    min_top_similarity: 0.45,
    min_top_gap: 0.05,
    strong_match_similarity: 0.85,
  },
};

// Python float(text) acceptance for the env threshold values:
// surrounding whitespace, sign, decimal/exponent forms, digit-group
// underscores between digits, and inf/infinity/nan spellings.
// Anything else is a ValueError in Python and falls back.
function pyFloat(raw: unknown): number | null {
  if (typeof raw !== "string") return null;
  const text = raw.trim();
  if (!text) return null;
  const lowered = text.toLowerCase();
  if (lowered === "inf" || lowered === "+inf" || lowered === "infinity" ||
      lowered === "+infinity") return Infinity;
  if (lowered === "-inf" || lowered === "-infinity") return -Infinity;
  if (lowered === "nan" || lowered === "+nan" || lowered === "-nan") {
    return NaN;
  }
  if (!/^[+-]?(\d(_?\d)*)?(\.\d(_?\d)*)?([eE][+-]?\d(_?\d)*)?$/.test(text) ||
      !/\d/.test(text)) {
    return null;
  }
  return Number(text.replaceAll("_", ""));
}

function envFloat(raw: unknown, fallback: number): number {
  if (typeof raw !== "string" || !raw.trim()) return fallback;
  const value = pyFloat(raw);
  return value === null ? fallback : value;
}

function configFromEnv(env: Obj): AbstentionConfig {
  return {
    min_top_similarity: envFloat(env.min_similarity, 0.08),
    min_top_gap: envFloat(env.min_gap, 0.05),
    strong_match_similarity: envFloat(env.strong_match, 0.85),
  };
}

function asConfig(value: unknown): AbstentionConfig | null {
  if (typeof value !== "object" || value === null || Array.isArray(value)) {
    return null;
  }
  const obj = value as Obj;
  const config: AbstentionConfig = {
    min_top_similarity: Number(obj.min_top_similarity),
    min_top_gap: Number(obj.min_top_gap),
    strong_match_similarity: Number(obj.strong_match_similarity),
  };
  if (!Number.isFinite(config.min_top_similarity) ||
      !Number.isFinite(config.min_top_gap) ||
      !Number.isFinite(config.strong_match_similarity)) {
    fail("invalid_config", "abstention config thresholds must be finite numbers");
  }
  return config;
}

export function embedderIdentity(provider: unknown, model: unknown): string {
  const p = typeof provider === "string" ? provider.trim().toLowerCase() : "";
  const m = typeof model === "string" ? model.trim().toLowerCase() : "";
  if (p && m) return `${p}:${m}`;
  return p || m || "unknown";
}

function pyTruthy(value: unknown): boolean {
  if (value === null || value === undefined || value === false) return false;
  if (typeof value === "number") return value !== 0 && !Number.isNaN(value);
  if (typeof value === "string") return value.length > 0;
  if (Array.isArray(value)) return value.length > 0;
  if (typeof value === "object") return Object.keys(value).length > 0;
  return true;
}

export function judgeResolveConfig(params: Obj): Obj {
  const identity = embedderIdentity(params.provider, params.model);
  const pinned = asConfig(params.pinned);
  if (pinned !== null) {
    return {
      config: pinned,
      calibration: {
        embedder: identity,
        calibrated: false,
        thresholds_from: "explicit",
        reason: "调用方显式固定阈值（评测重放或测试），不是该 provider 的评测证据",
      },
    };
  }
  const env = asObj(params.env);
  const declared = typeof env.calibrated_for === "string"
    ? env.calibrated_for.trim().toLowerCase()
    : "";
  if (declared) {
    if (declared !== identity) {
      return {
        config: { ...UNCALIBRATED },
        calibration: {
          embedder: identity,
          calibrated: false,
          thresholds_from: "uncalibrated",
          reason:
            `JARVIS_KB_ABSTAIN_CALIBRATED_FOR=${declared} 是另一个 embedding 的校准；` +
            `当前是 ${identity}，不沿用它的阈值`,
        },
      };
    }
    const complete = [env.min_similarity, env.min_gap, env.strong_match]
      .every((raw) => typeof raw === "string" && raw.trim().length > 0);
    if (!complete) {
      return {
        config: { ...UNCALIBRATED },
        calibration: {
          embedder: identity,
          calibrated: false,
          thresholds_from: "uncalibrated",
          reason:
            `JARVIS_KB_ABSTAIN_CALIBRATED_FOR 声明了 ${identity}，但三个阈值环境变量` +
            "没有全部设置；半个校准不可用",
        },
      };
    }
    return {
      config: configFromEnv(env),
      calibration: {
        embedder: identity,
        calibrated: true,
        thresholds_from: identity,
        reason: null,
      },
    };
  }
  const profile = CALIBRATED_PROFILES[identity];
  if (profile) {
    return {
      config: { ...profile },
      calibration: {
        embedder: identity,
        calibrated: true,
        thresholds_from: identity,
        reason: null,
      },
    };
  }
  return {
    config: { ...UNCALIBRATED },
    calibration: {
      embedder: identity,
      calibrated: false,
      thresholds_from: "uncalibrated",
      reason:
        "该 embedding provider/model 没有评测证据：使用宽松弃答（宁可少弃答，" +
        "也不把有答案的问题判成没找到）；先运行 " +
        "python -m src.knowledge.evaluation --provider <provider>，再设置 " +
        `JARVIS_KB_ABSTAIN_CALIBRATED_FOR=${identity} 和三个阈值环境变量以启用严格弃答`,
    },
  };
}

// Python round(value, 4): half-even on the binary double.
function round4(value: number): number {
  if (!Number.isFinite(value)) return value;
  // Exact binary half-even rounding (Python round): decompose the
  // double and round value * 10000 as an exact rational, so a
  // decimal halfway spelling that is not exact in binary
  // (0.12345) rounds by its true binary value, while an exact
  // binary halfway (0.03125) goes to even.
  const view = new DataView(new ArrayBuffer(8));
  view.setFloat64(0, value);
  const bits = view.getBigUint64(0);
  const negative = (bits >> 63n) === 1n;
  const exponent = Number((bits >> 52n) & 0x7ffn);
  const fraction = bits & ((1n << 52n) - 1n);
  const mantissa = exponent === 0 ? fraction : fraction | (1n << 52n);
  const shift = (exponent === 0 ? -1074 : exponent - 1075);
  const numerator = mantissa * 10_000n;
  let units: bigint;
  if (shift >= 0) {
    units = numerator << BigInt(shift);
  } else {
    const divisor = 1n << BigInt(-shift);
    const quotient = numerator / divisor;
    const remainder = numerator % divisor;
    const twice = remainder * 2n;
    units = twice > divisor ||
        (twice === divisor && quotient % 2n === 1n)
      ? quotient + 1n
      : quotient;
  }
  const signed = negative ? -units : units;
  return Number(signed) / 10_000;
}

function thresholdsOf(config: AbstentionConfig): Obj {
  return {
    min_top_score: config.min_top_similarity,
    min_score_gap: config.min_top_gap,
  };
}

export function judgeAssess(params: Obj): Obj {
  const config = asConfig(params.config) ?? configFromEnv(asObj(params.env));
  let zeroScoreAllowed = params.zero_score_allowed === true;
  zeroScoreAllowed = zeroScoreAllowed || config.min_top_similarity <= 0.0;
  const pairs: Array<[string, number]> = [];
  if (Array.isArray(params.similarities)) {
    for (const item of params.similarities) {
      if (Array.isArray(item) && item.length >= 2) {
        pairs.push([String(item[0]), Number(item[1])]);
      }
    }
  }
  // Stable descending sort: ties keep the caller's insertion order,
  // exactly like the deleted Python sorted(..., reverse=True).
  const ordered = [...pairs].sort((a, b) => b[1] - a[1]);
  const lexicalCandidates = Number(params.lexical_candidates ?? 0);
  if (ordered.length === 0) {
    return {
      confident: false,
      status: NO_RELEVANT,
      reason: params.empty_corpus === true
        ? "empty_corpus"
        : "below_threshold",
      top_score: null,
      runner_up_score: null,
      gap: null,
      candidate_count: 0,
      lexical_candidates: lexicalCandidates,
      distribution: [],
      thresholds: thresholdsOf(config),
      checks: {
        absolute: false,
        relative: false,
        strong_match: false,
        lexical: false,
      },
    };
  }
  const topScore = ordered[0][1];
  const runnerUpScore = ordered.length > 1 ? ordered[1][1] : null;
  const gap = runnerUpScore !== null ? topScore - runnerUpScore : topScore;
  const documentBest = new Map<string, number>();
  for (const [chunkId, score] of ordered) {
    const cut = chunkId.lastIndexOf("#");
    const document = cut >= 0 ? chunkId.slice(0, cut) : chunkId;
    const best = documentBest.get(document);
    if (best === undefined || score > best) {
      documentBest.set(document, score);
    }
  }
  const documentScores = [...documentBest.values()].sort((a, b) => b - a);
  const docRunnerUp = documentScores.length > 1 ? documentScores[1] : null;
  const docGap = docRunnerUp !== null ? topScore - docRunnerUp : null;
  const bandGap = docGap !== null ? docGap : gap;

  const absolute = topScore >= config.min_top_similarity;
  const relative = bandGap >= config.min_top_gap;
  const strongMatch = topScore >= config.strong_match_similarity;
  const lexical = lexicalCandidates > 0;
  const floorMargin = config.min_top_similarity * (1.0 + config.min_top_gap);
  const lexicalRescue = lexical && topScore >= floorMargin;
  const degenerate = ordered.every(([, score]) => score === 0.0);
  const confident = degenerate
    ? zeroScoreAllowed || lexical
    : absolute && (relative || strongMatch || lexicalRescue);
  const reason = confident
    ? null
    : !absolute
      ? "below_threshold"
      : "ambiguous";
  const distributionSize = Number(params.distribution_size ?? 5);
  const distribution = distributionSize >= 0
    ? ordered.slice(0, distributionSize)
    : ordered.slice(0, Math.max(0, ordered.length + distributionSize));
  return {
    confident,
    status: confident ? STATUS_OK : NO_RELEVANT,
    reason,
    top_score: round4(topScore),
    runner_up_score: runnerUpScore !== null ? round4(runnerUpScore) : null,
    gap: round4(gap),
    candidate_count: ordered.length,
    lexical_candidates: lexicalCandidates,
    distribution: distribution.map(([chunkId, score]) => ({
      chunk_id: chunkId,
      score: round4(score),
    })),
    thresholds: thresholdsOf(config),
    checks: {
      absolute,
      relative,
      strong_match: strongMatch,
      lexical,
      lexical_rare: params.lexical_rare_match === true,
      doc_gap: docGap !== null ? round4(docGap) : null,
      doc_runner_up_score: docRunnerUp !== null ? round4(docRunnerUp) : null,
    },
  };
}

export interface KnowledgeAbstentionRequest {
  space_id?: unknown;
  method?: unknown;
  params?: Obj;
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

export function dispatchKnowledgeAbstention(
  request: KnowledgeAbstentionRequest,
): Record<string, unknown> {
  const envelopeSpace = typeof request.space_id === "string"
    ? request.space_id.trim()
    : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = request.params ?? {};
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.knowledge_space_id);
  switch (request.method) {
    case "resolve_config":
      return judgeResolveConfig(params);
    case "config_from_env":
      return { config: configFromEnv(asObj(params.env)) };
    case "identity":
      return { identity: embedderIdentity(params.provider, params.model) };
    case "assess":
      return judgeAssess(params);
    case "status":
      return {
        status: pyTruthy(asObj(params.assessment).confident)
          ? STATUS_OK
          : NO_RELEVANT,
      };
    default:
      return fail(
        "unknown_method",
        `unknown knowledge abstention method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as KnowledgeAbstentionRequest;
    process.stdout.write(
      JSON.stringify({ ok: true, result: dispatchKnowledgeAbstention(request) }),
    );
  } catch (error) {
    const err = error as Error & { reason?: string };
    process.stdout.write(
      JSON.stringify({
        ok: false,
        error: { name: err.name, message: err.message, reason: err.reason },
      }),
    );
    process.exitCode = 1;
  }
}
