// Roster payload core: the dashboard roster aggregation
// judgement (capability-registry kernel -> display domain
// and capability-layer phase -> display band grouping with
// Python phase-number parsing; provider required-env
// catalogue, configured / is-mock / active-mock judgement
// and registered/configured counts; roster totals) as
// deterministic verdicts. This core stores nothing and
// reads nothing -- Python keeps the registry file, YAML
// parsing, employee store, provider registry/env reads
// (presence booleans only), provider instance and all
// rendering (names, ids, model, timestamps) as single
// truth and passes typed facts only: public kernel /
// provider-type strings, the registry phase text, env
// presence booleans, honesty-mode typed fact and counts.
// Employee names/ids, key values, model names, paths and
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
// src/ai/roster_payload.py): the rules are JARVIS's own
// judgement, moved here verbatim so the roster has ONE
// authority; the Python copy is deleted. Quirks
// preserved: unknown kernel/phase fall to "other", phase
// parsing collects every Python str.isdigit() character
// of str(phase or "") and int()s the concatenation
// (Unicode decimal digits parse by value; digit-but-not-
// decimal characters such as superscripts make int()
// raise ValueError, surfaced as an error fact carrying
// the exact digit string), a layer test_count is used
// only when truthy else 0, mock/ollama need no key to be
// configured, a generic AI_PROVIDER_KEY configures any
// keyed provider, and collection errors captured in
// Python keep their sequence position against phase
// errors. The digit tables below are the Python
// unicodedata isdigit/decimal ranges at port time.
//
// Space guard layer + JSON dispatch are the JARVIS seam:
// roster aggregation is process-global judgement over
// already-read facts, so calls travel under the
// global_legacy envelope bucket; the signed envelope
// Space must match the params Space (enforced in
// server.ts), and a payload claiming a Space must claim
// the envelope Space. Sidecar unavailable fails closed
// in Python: the call raises, no roster verdict is
// fabricated.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class RosterPayloadCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;

  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "RosterPayloadCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new RosterPayloadCoreError(reason, message, params);
}

type Obj = Record<string, unknown>;

function asObj(value: unknown): Obj {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? (value as Obj)
    : {};
}

function asList(value: unknown): Obj[] {
  return Array.isArray(value) ? value.map(asObj) : [];
}

const DOMAIN_BY_KERNEL: Record<string, string> = {
  context: "cognition",
  memory: "cognition",
  event: "cognition",
  capability: "cognition",
  execution: "execution",
  resource: "execution",
  plugin: "execution",
  network: "execution",
  policy: "governance",
  security: "governance",
  audit: "governance",
  identity: "trust",
  trust: "trust",
  evaluation: "trust",
};

const DOMAIN_LABELS: Record<string, string> = {
  cognition: "认知内核",
  execution: "执行内核",
  governance: "治理内核",
  trust: "信任内核",
};

const BAND_BY_PHASE: Record<number, string> = {
  9: "loop",
  10: "loop",
  11: "loop",
  12: "org",
  13: "org",
  14: "org",
  15: "world",
  16: "world",
  17: "world",
  18: "evo",
  19: "evo",
  20: "evo",
  21: "evo",
};

const BAND_LABELS: Record<string, string> = {
  loop: "内核闭环",
  org: "组织与任务",
  world: "世界与治理",
  evo: "验证与进化",
};

const PROVIDER_KEY_ENVS: Record<string, string[]> = {
  mock: [],
  openai: ["OPENAI_API_KEY"],
  anthropic: ["ANTHROPIC_API_KEY"],
  google: ["GOOGLE_API_KEY"],
  ollama: ["OLLAMA_BASE_URL"],
  moonshot: ["MOONSHOT_API_KEY"],
  deepseek: ["DEEPSEEK_API_KEY"],
};

const PROVIDER_LABELS: Record<string, string> = {
  mock: "模拟服务（内置）",
  openai: "OpenAI",
  anthropic: "Anthropic Claude",
  google: "Google Gemini",
  ollama: "Ollama（本地）",
  moonshot: "Moonshot Kimi",
  deepseek: "DeepSeek",
};

// Python str.isdigit() codepoint ranges: decimal-digit
// blocks (value = offset in block) and digit-but-not-
// decimal ranges (int() rejects these).
const DECIMAL_RANGES: Array<[number, number]> = [[48,57],[1632,1641],[1776,1785],[1984,1993],[2406,2415],[2534,2543],[2662,2671],[2790,2799],[2918,2927],[3046,3055],[3174,3183],[3302,3311],[3430,3439],[3558,3567],[3664,3673],[3792,3801],[3872,3881],[4160,4169],[4240,4249],[6112,6121],[6160,6169],[6470,6479],[6608,6617],[6784,6793],[6800,6809],[6992,7001],[7088,7097],[7232,7241],[7248,7257],[42528,42537],[43216,43225],[43264,43273],[43472,43481],[43504,43513],[43600,43609],[44016,44025],[65296,65305],[66720,66729],[68912,68921],[69734,69743],[69872,69881],[69942,69951],[70096,70105],[70384,70393],[70736,70745],[70864,70873],[71248,71257],[71360,71369],[71472,71481],[71904,71913],[72016,72025],[72784,72793],[73040,73049],[73120,73129],[73552,73561],[92768,92777],[92864,92873],[93008,93017],[120782,120831],[123200,123209],[123632,123641],[124144,124153],[125264,125273],[130032,130041]];
const OTHER_DIGIT_RANGES: Array<[number, number]> = [[178,179],[185,185],[4969,4977],[6618,6618],[8304,8304],[8308,8313],[8320,8329],[9312,9320],[9332,9340],[9352,9360],[9450,9450],[9461,9469],[9471,9471],[10102,10110],[10112,10120],[10122,10130],[68160,68163],[69216,69224],[69714,69722],[127232,127242]];

function digitValue(cp: number): number | null {
  for (const [lo, hi] of DECIMAL_RANGES) {
    if (cp >= lo && cp <= hi) return cp - lo;
  }
  return null;
}

function isOtherDigit(cp: number): boolean {
  for (const [lo, hi] of OTHER_DIGIT_RANGES) {
    if (cp >= lo && cp <= hi) return true;
  }
  return false;
}

// Python: digits = "".join(ch for ch in text if
// ch.isdigit()); int(digits) if digits else None.
// Returns {value} (null when no digits, or a huge number
// capped above every band), or {errorDigits} when int()
// would raise ValueError.
function parsePhase(
  text: string,
): { value: number | null } | { errorDigits: string } {
  let digits = "";
  let value = 0;
  let huge = false;
  let bad = false;
  for (const ch of text) {
    const cp = ch.codePointAt(0) as number;
    const dv = digitValue(cp);
    if (dv !== null) {
      digits += ch;
      if (!huge) {
        value = value * 10 + dv;
        if (value > 1000000) huge = true;
      }
    } else if (isOtherDigit(cp)) {
      digits += ch;
      bad = true;
    }
  }
  if (!digits) return { value: null };
  if (bad) return { errorDigits: digits };
  return { value: huge ? Number.MAX_SAFE_INTEGER : value };
}

function registryVerdict(params: Obj): Obj {
  const errorStage =
    typeof params.error_stage === "string" ? params.error_stage : null;
  const errorIndex =
    typeof params.error_index === "number" ? params.error_index : null;
  if (errorStage === "kernel") {
    return {
      error: "python",
      error_stage: errorStage,
      error_index: errorIndex,
      error_digits: null,
      kernels: [],
      layers: [],
      domains: [],
      bands: [],
    };
  }
  const kernels = asList(params.kernels).map((entry) => {
    const kernel = typeof entry.kernel === "string" ? entry.kernel : "";
    const domain = DOMAIN_BY_KERNEL[kernel] ?? "other";
    return { domain, domain_label: DOMAIN_LABELS[domain] ?? "其他" };
  });
  const layers: Obj[] = [];
  const rawLayers = asList(params.layers);
  for (let i = 0; i < rawLayers.length; i += 1) {
    const entry = rawLayers[i];
    const phaseText =
      typeof entry.phase_text === "string" ? entry.phase_text : "";
    const parsed = parsePhase(phaseText);
    if ("errorDigits" in parsed) {
      return {
        error: "ValueError",
        error_stage: "layer",
        error_index: i,
        error_digits: parsed.errorDigits,
        kernels: [],
        layers: [],
        domains: [],
        bands: [],
      };
    }
    const band =
      parsed.value !== null ? (BAND_BY_PHASE[parsed.value] ?? "other") : "other";
    layers.push({
      band,
      band_label: BAND_LABELS[band] ?? "其他",
      tests_use_value: entry.tests_truthy === true,
    });
  }
  if (errorStage === "layer") {
    return {
      error: "python",
      error_stage: errorStage,
      error_index: errorIndex,
      error_digits: null,
      kernels: [],
      layers: [],
      domains: [],
      bands: [],
    };
  }
  return {
    error: null,
    error_stage: null,
    error_index: null,
    error_digits: null,
    kernels,
    layers,
    domains: Object.entries(DOMAIN_LABELS).map(([key, label]) => ({
      key,
      label,
    })),
    bands: Object.entries(BAND_LABELS).map(([key, label]) => ({ key, label })),
    // Catalogue surfaces for parity tests (sole authority).
    domain_by_kernel: DOMAIN_BY_KERNEL,
    domain_labels: DOMAIN_LABELS,
    band_by_phase: Object.fromEntries(
      Object.entries(BAND_BY_PHASE).map(([k, v]) => [k, v]),
    ),
    band_labels: BAND_LABELS,
  };
}

function providerCatalogueVerdict(params: Obj): Obj {
  const items = asList(params.types).map((entry) => {
    const value =
      entry.kind === "str" && typeof entry.value === "string"
        ? entry.value
        : null;
    return {
      required_env:
        value !== null ? (PROVIDER_KEY_ENVS[value] ?? []) : [],
      label: value !== null ? (PROVIDER_LABELS[value] ?? null) : null,
    };
  });
  return {
    items,
    provider_key_envs: PROVIDER_KEY_ENVS,
    provider_labels: PROVIDER_LABELS,
  };
}

function providersVerdict(params: Obj): Obj {
  const mode = asObj(params.mode);
  const modeIsMock = mode.kind === "str" && mode.value === "mock";
  const rawItems = asList(params.items);
  const items = rawItems.map((entry) => {
    const value =
      entry.kind === "str" && typeof entry.value === "string"
        ? entry.value
        : null;
    const required = Array.isArray(entry.required_env)
      ? entry.required_env
      : [];
    const keysPresent = Array.isArray(entry.keys_present)
      ? entry.keys_present
      : [];
    const configured =
      required.length === 0 || value === "ollama"
        ? true
        : keysPresent.length > 0 || entry.generic_key === true;
    const equalsActive = entry.equals_active === true;
    return {
      label: value !== null ? (PROVIDER_LABELS[value] ?? null) : null,
      configured,
      active: equalsActive,
      is_mock: entry.is_mock === true,
      is_active_provider_mock: equalsActive && modeIsMock,
    };
  });
  const errorIndex =
    typeof params.error_index === "number" ? params.error_index : null;
  return {
    error: errorIndex !== null ? "python" : null,
    error_index: errorIndex,
    items,
    registered_count: rawItems.length,
    configured_count: items.filter((item) => item.configured).length,
  };
}

function totalsVerdict(params: Obj): Obj {
  const kernels = typeof params.kernels === "number" ? params.kernels : 0;
  const layers = typeof params.layers === "number" ? params.layers : 0;
  const employees =
    typeof params.employees === "number" ? params.employees : 0;
  return {
    available: params.available_truthy === true,
    totals: {
      kernels,
      layers,
      registry_entries: kernels + layers,
      employees,
    },
  };
}

export interface RosterPayloadRequest {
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

export function dispatchRosterPayload(
  request: RosterPayloadRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.roster_payload_space_id);
  switch (request.method) {
    case "registry":
      return registryVerdict(params);
    case "provider_catalogue":
      return providerCatalogueVerdict(params);
    case "providers":
      return providersVerdict(params);
    case "totals":
      return totalsVerdict(params);
    default:
      return fail(
        "unknown_method",
        `unknown roster payload method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as RosterPayloadRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchRosterPayload(request),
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
