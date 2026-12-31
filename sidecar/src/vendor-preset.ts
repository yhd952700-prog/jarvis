// Vendor preset validation judgement core: validate the vendor
// preset tables (built-in provider presets + OpenAI-compatible
// presets: no preset ever carries an api_key, base_url must be
// https with the local Ollama http://127.0.0.1 exception for
// built-ins only, built-in provider names must be supported
// protocol adapters, ids never duplicate across both tables,
// compat presets carry label/base_url/model keys, model names
// non-empty with the volcengine_ark endpoint-id exception) and
// plan a runtime custom-preset registration (candidate field
// normalisation, api_key refusal, empty/built-in-duplicate id
// refusal, merged-table validation with exact problem texts).
// Deterministic judgement only: this core reads no files and
// stores nothing -- Python keeps the preset tables, the custom
// overlay file reading/writing and the gateway endpoint as
// single truth and applies the verdict. Preset ids, labels,
// base_urls and model names are public vendor metadata and are
// the judgement input; an api_key VALUE never crosses IPC --
// Python fact extraction sends key NAMES only, so the
// no-key-in-preset rule is judged on presence, never on a
// credential. No user content and no credential crosses IPC.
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
// deleted Python judgement in src/ai/vendor_presets.py):
// - The validation rules and exact Chinese problem/error texts
//   are JARVIS's own judgement, moved here verbatim so vendor
//   preset judgement has ONE authority; the Python copy is
//   deleted.
// - Python value semantics are kept for JSON-crossing values:
//   ``value or ""`` truthiness on the typed surface (string or
//   null), Python strip whitespace, and raw (unstripped)
//   base_url/id prefix checks exactly as the Python judgement
//   did. Non-string/non-null judged values are outside the
//   typed adapter contract and are refused, never guessed.
// - Space guard layer + JSON dispatch are the JARVIS seam (Space
//   added last per Hughes ruling): the signed envelope Space must
//   match the params Space (enforced in server.ts), and a payload
//   claiming a Space must claim the envelope Space. The vendor
//   preset registry is global, so calls travel under the
//   global_legacy bucket, which grants nothing. Sidecar
//   unavailable fails closed in Python: validation raises and
//   registration is refused -- no preset is written and no
//   problem list is fabricated locally.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export const GLOBAL_SPACE = "global_legacy";

export class VendorPresetError extends Error {
  reason: string;

  constructor(reason: string, message: string) {
    super(message);
    this.name = "VendorPresetError";
    this.reason = reason;
  }
}

function fail(reason: string, message: string): never {
  throw new VendorPresetError(reason, message);
}

type Obj = Record<string, unknown>;

function asObj(value: unknown): Obj {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? (value as Obj)
    : {};
}

function reqString(value: unknown, field: string): string {
  if (typeof value !== "string") {
    fail("preset_invalid", `${field} must be a string`);
  }
  return value as string;
}

function optString(value: unknown, field: string): string {
  // Python ``value or ""`` for the typed adapter surface: null and
  // empty string both become "".
  if (value === null || value === undefined || value === "") return "";
  return reqString(value, field);
}

function reqStringList(value: unknown, field: string): string[] {
  if (!Array.isArray(value)) {
    fail("preset_invalid", `${field} must be a list`);
  }
  return value.map((item, index) => reqString(item, `${field}[${index}]`));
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

interface ProviderFact {
  name: string;
  keys: string[];
  baseUrl: string;
  model: string;
}

interface CompatFact {
  keys: string[];
  id: string;
  baseUrl: string;
  model: string;
}

function providerFacts(value: unknown, field: string): ProviderFact[] {
  if (!Array.isArray(value)) {
    fail("preset_invalid", `${field} must be a list`);
  }
  return value.map((item, index) => {
    const fact = asObj(item);
    return {
      name: reqString(fact.name, `${field}[${index}].name`),
      keys: reqStringList(fact.keys, `${field}[${index}].keys`),
      baseUrl: optString(fact.base_url, `${field}[${index}].base_url`),
      model: optString(fact.model, `${field}[${index}].model`),
    };
  });
}

function compatFacts(value: unknown, field: string): CompatFact[] {
  if (!Array.isArray(value)) {
    fail("preset_invalid", `${field} must be a list`);
  }
  return value.map((item, index) => {
    const fact = asObj(item);
    return {
      keys: reqStringList(fact.keys, `${field}[${index}].keys`),
      id: optString(fact.id, `${field}[${index}].id`),
      baseUrl: optString(fact.base_url, `${field}[${index}].base_url`),
      model: optString(fact.model, `${field}[${index}].model`),
    };
  });
}

function validateProblems(
  providers: ProviderFact[],
  compat: CompatFact[],
  supported: string[],
): string[] {
  const problems: string[] = [];
  const seen = new Set<string>();
  const supportedSet = new Set(supported);
  for (const preset of providers) {
    const name = preset.name;
    if (seen.has(name)) {
      problems.push(`内置预设 id 重复：${name}`);
    }
    seen.add(name);
    if (preset.keys.includes("api_key")) {
      problems.push(`预设 ${name} 带 api_key（预设永不带 Key）`);
    }
    const baseUrl = preset.baseUrl;
    if (
      baseUrl &&
      !baseUrl.startsWith("https://") &&
      !baseUrl.startsWith("http://127.0.0.1")
    ) {
      problems.push(`预设 ${name} 的 base_url 不是 https：${baseUrl}`);
    }
    if (!supportedSet.has(name)) {
      problems.push(`预设 ${name} 的 provider 不在 SUPPORTED_PROVIDERS 里`);
    }
    if (!pyStrip(preset.model)) {
      problems.push(`预设 ${name} 没有默认模型名`);
    }
  }
  for (const item of compat) {
    const presetId = item.id;
    if (!presetId) {
      problems.push("兼容预设有空 id");
      continue;
    }
    if (seen.has(presetId)) {
      problems.push(`兼容预设 id 重复：${presetId}`);
    }
    seen.add(presetId);
    if (item.keys.includes("api_key")) {
      problems.push(`预设 ${presetId} 带 api_key（预设永不带 Key）`);
    }
    for (const key of ["label", "base_url", "model"]) {
      if (!item.keys.includes(key)) {
        problems.push(`预设 ${presetId} 缺少 ${key}`);
      }
    }
    const baseUrl = item.baseUrl;
    if (baseUrl && !baseUrl.startsWith("https://")) {
      problems.push(`预设 ${presetId} 的 base_url 不是 https：${baseUrl}`);
    }
    if (presetId !== "volcengine_ark" && !pyStrip(item.model)) {
      problems.push(`预设 ${presetId} 没有默认模型名`);
    }
  }
  return problems;
}

function judgeValidate(params: Obj): Record<string, unknown> {
  const problems = validateProblems(
    providerFacts(params.provider_presets, "provider_presets"),
    compatFacts(params.compat_presets, "compat_presets"),
    reqStringList(params.supported_providers, "supported_providers"),
  );
  return { problems };
}

function judgeRegisterPlan(params: Obj): Record<string, unknown> {
  const itemKeys = reqStringList(params.item_keys, "item_keys");
  const raw = asObj(params.item);
  // Candidate normalisation exactly as the deleted Python
  // judgement: str(value or "").strip() per field, fixed key set.
  const candidate = {
    id: pyStrip(optString(raw.id, "item.id")),
    label: pyStrip(optString(raw.label, "item.label")),
    base_url: pyStrip(optString(raw.base_url, "item.base_url")),
    model: pyStrip(optString(raw.model, "item.model")),
    hint: pyStrip(optString(raw.hint, "item.hint")),
  };
  if (itemKeys.includes("api_key")) {
    fail(
      "preset_refused",
      "预设永不带 Key：请去掉 api_key 字段，Key 在接入时单独填。",
    );
  }
  if (!candidate.id) {
    fail("preset_refused", "预设 id 不能为空");
  }
  const providers = providerFacts(params.provider_presets, "provider_presets");
  if (providers.some((preset) => preset.name === candidate.id)) {
    fail("preset_refused", `预设 id 与内置厂商重名：${candidate.id}`);
  }
  const compat = compatFacts(params.compat_presets, "compat_presets");
  compat.push({
    keys: ["id", "label", "base_url", "model", "hint"],
    id: candidate.id,
    baseUrl: candidate.base_url,
    model: candidate.model,
  });
  const problems = validateProblems(
    providers,
    compat,
    reqStringList(params.supported_providers, "supported_providers"),
  );
  if (problems.length) {
    fail("preset_refused", problems.join("；"));
  }
  return { candidate };
}

export interface VendorPresetRequest {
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

export function dispatchVendorPreset(
  request: VendorPresetRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.preset_space_id);
  switch (request.method) {
    case "validate":
      return judgeValidate(params);
    case "register_plan":
      return judgeRegisterPlan(params);
    default:
      return fail(
        "unknown_method",
        `unknown vendor preset method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as VendorPresetRequest;
    process.stdout.write(
      JSON.stringify({ ok: true, result: dispatchVendorPreset(request) }),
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
