// Reasoning params core: the reasoning-depth parameter
// judgement (only the exact "hard" route grade carries
// params; per-provider model-family support: OpenAI
// gpt-5/o-series reasoning_effort, Anthropic manual
// extended thinking for Claude 3.7/Sonnet 4/Opus 4 with
// Opus 4.6+ excluded, Google Gemini 2.5 thinking budget
// vs Gemini 3+ thinking level, DeepSeek thinking switch
// plus effort, Moonshot Kimi K3 effort vs K2 thinking
// switch, Ollama gpt-oss level vs thinking-model boolean;
// plus the compact ledger label) as deterministic
// verdicts. This core stores nothing and reads nothing --
// Python keeps the provider classes, request-body
// construction and usage accounting as single truth and
// passes typed facts only: the str(value or "") forms of
// provider / model / grade. Provider keys and model
// names are public vendor catalogue metadata (the
// vendor-preset precedent) and are the judgement input;
// no user content, no principal name and no credential
// crosses IPC.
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
// src/ai/reasoning_params.py):
// - The rules and mapping values are JARVIS's own
//   judgement, moved here verbatim so the verdict has
//   ONE authority; the Python copy is deleted. Quirks
//   preserved: the grade must equal "hard" exactly (no
//   strip, no lower), provider/model are strip+lower
//   normalised, the Anthropic manual-mode exclusion
//   wins over the thinking prefix, Moonshot/Ollama
//   markers match anywhere in the model name, unknown
//   provider / unsupported model / non-hard grade all
//   yield empty params and an empty label, and the
//   label renders Python str() forms (True, not true)
//   with inner dict keys sorted.
// - Fact encoding is Python-side shape conversion only:
//   str(value or "") per field, so None/0/False/empty
//   collapse to "" exactly as the deleted judgement
//   saw them. Custom objects with side-effecting
//   __str__/__bool__ are outside the typed surface.
// - Space guard layer + JSON dispatch are the JARVIS
//   seam: reasoning params are process-global catalogue
//   judgement, so calls travel under the global_legacy
//   envelope bucket; the signed envelope Space must
//   match the params Space (enforced in server.ts), and
//   a payload claiming a Space must claim the envelope
//   Space. Sidecar unavailable fails closed in Python:
//   the call raises and no params/label verdict is
//   fabricated locally.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class ReasoningParamsCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;

  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "ReasoningParamsCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new ReasoningParamsCoreError(reason, message, params);
}

type Obj = Record<string, unknown>;

function asObj(value: unknown): Obj {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? (value as Obj)
    : {};
}

function reqString(value: unknown, field: string): string {
  if (typeof value !== "string") {
    fail("params_invalid", `${field} must be a string`);
  }
  return value as string;
}

// Python str.strip() whitespace set (str.isspace): ASCII whitespace,
// \x1c-\x1f, \x85, and the Unicode space separators.
const PY_SPACE =
  "\\t\\n\\v\\f\\r \\x1c\\x1d\\x1e\\x1f\\x85\\xa0\\u1680\\u2000-\\u200a" +
  "\\u2028\\u2029\\u202f\\u205f\\u3000";
const PY_STRIP_RE = new RegExp(`^[${PY_SPACE}]+|[${PY_SPACE}]+$`, "g");

function pyStrip(value: string): string {
  return value.replace(PY_STRIP_RE, "");
}

function norm(value: string): string {
  return pyStrip(value).toLowerCase();
}

const HARD_GRADE = "hard";
const OPENAI_REASONING_RE = /^(gpt-5|o[0-9])/;
const ANTHROPIC_THINKING_PREFIXES = [
  "claude-3-7",
  "claude-sonnet-4",
  "claude-opus-4",
];
const ANTHROPIC_MANUAL_EXCLUDED_PREFIXES = [
  "claude-opus-4-6",
  "claude-opus-4-7",
  "claude-opus-4-8",
];
const OLLAMA_THINKING_MARKERS = [
  "qwen3",
  "deepseek-r1",
  "deepseek-v3",
  "magistral",
  "cogito",
  "phi4-reasoning",
];

type Params = Record<string, unknown>;

function judge(providerRaw: string, modelRaw: string, grade: string): Params {
  if (grade !== HARD_GRADE) return {};
  const m = norm(modelRaw);
  const key = norm(providerRaw);

  if (key === "openai") {
    if (OPENAI_REASONING_RE.test(m)) return { reasoning_effort: "high" };
    return {};
  }
  if (key === "anthropic") {
    if (ANTHROPIC_MANUAL_EXCLUDED_PREFIXES.some((p) => m.startsWith(p))) {
      return {};
    }
    if (ANTHROPIC_THINKING_PREFIXES.some((p) => m.startsWith(p))) {
      return { thinking: { type: "enabled", budget_tokens: 8192 } };
    }
    return {};
  }
  if (key === "google") {
    if (m.startsWith("gemini-2.5")) {
      return { thinking_config: { thinking_budget: 8192 } };
    }
    if (m.startsWith("gemini-3")) {
      return { thinking_config: { thinking_level: "HIGH" } };
    }
    return {};
  }
  if (key === "deepseek") {
    if (m.startsWith("deepseek")) {
      return {
        thinking: { type: "enabled" },
        reasoning_effort: "high",
      };
    }
    return {};
  }
  if (key === "moonshot") {
    if (m.includes("kimi-k3")) return { reasoning_effort: "high" };
    if (m.includes("kimi")) return { thinking: { type: "enabled" } };
    return {};
  }
  if (key === "ollama") {
    if (m.includes("gpt-oss")) return { think: "high" };
    if (OLLAMA_THINKING_MARKERS.some((marker) => m.includes(marker))) {
      return { think: true };
    }
    return {};
  }
  return {};
}

function pyStr(value: unknown): string {
  if (value === true) return "True";
  if (value === false) return "False";
  return String(value);
}

function label(providerRaw: string, modelRaw: string, grade: string): string {
  const params = judge(providerRaw, modelRaw, grade);
  const names = Object.keys(params);
  if (names.length === 0) return "";
  const parts: string[] = [];
  for (const name of names) {
    const value = params[name];
    if (value !== null && typeof value === "object") {
      const inner = Object.keys(value as Obj)
        .sort()
        .map((k) => `${k}=${pyStr((value as Obj)[k])}`)
        .join(",");
      parts.push(`${name}={${inner}}`);
    } else {
      parts.push(`${name}=${pyStr(value)}`);
    }
  }
  return `${norm(providerRaw)}:` + parts.join(";");
}

export interface ReasoningParamsRequest {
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

export function dispatchReasoningParams(
  request: ReasoningParamsRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.reasoning_params_space_id);
  const provider = reqString(params.provider, "provider");
  const model = reqString(params.model, "model");
  const grade = reqString(params.grade, "grade");
  switch (request.method) {
    case "params":
      return { params: judge(provider, model, grade) };
    case "label":
      return { label: label(provider, model, grade) };
    default:
      return fail(
        "unknown_method",
        `unknown reasoning params method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as ReasoningParamsRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchReasoningParams(request),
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
