// Diarization judgement core: the deterministic
// verdicts behind src/voice/diarization.py --
// model-path env/default selection with is_file /
// non-empty gates, engine presence, status
// available/engine/hint/note selection, diarize
// empty/size/num_speakers/available gate order,
// turn end>start keep/drop, and assign_speakers
// overlap-max first-wins selection with honest
// None speaker. The former Python judgement is
// deleted; this core is the ONE authority. It
// stores nothing and reads nothing -- Python
// keeps the sherpa-onnx engine, audio decode,
// model files and all data, passing typed facts
// only (gate booleans, endpoint int/float facts);
// recording bytes, transcript text, model paths
// and env values never cross, they are refilled
// locally. A probe exception is re-raised locally
// from the source this core selects in the old
// evaluation order (the adapter probes in the old
// order and stops probing where the old code
// short-circuited). Cold path (voice status /
// diarize endpoints, user-triggered); a core
// outage fails closed and no speaker verdict is
// fabricated.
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
// judgement): the rules are JARVIS's own
// judgement, moved here verbatim. Quirks
// preserved: a configured-but-missing model path
// yields None, never the default fallback; the
// size message still says 25MB even when the
// byte-limit fact is monkeypatched smaller
// (adapter refills that text); num_speakers -1
// means auto, 0 and below -1 are rejected; a
// turn with end <= start (nan included) is
// dropped; overlap ties keep the first turn;
// zero/negative/nan overlap never assigns, the
// speaker stays None. Narrowing registered:
// non-standard operands (evil truthiness/len/
// comparison/attribute probes, non-int/float
// endpoints) keep their Python probes locally
// and this core selects the error source /
// verdict for the extracted facts; once an evil
// overlap enters a segment the remaining
// selection for that segment stays local (the
// core still gates every turn, fail-closed);
// standard endpoints cross as exact int decimal
// strings / float reprs and overlap arithmetic
// plus comparison here are exact (BigInt for
// int-int, IEEE double for float, exact
// int-vs-float comparison, Python min/max
// nan-first-arg semantics, huge-int-to-float
// overflow reported for local re-raise); the
// byte limit crosses as a typed fact so the
// module-global monkeypatch surface keeps
// working, while the comparison verdict is this
// core's.
//
// Space guard layer + JSON dispatch are the
// JARVIS seam: judgement travels under the
// global_legacy envelope (diarization gates are
// owner-global; no Space data crosses); a
// payload claiming a Space must claim the
// envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class DiarizationCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "DiarizationCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new DiarizationCoreError(reason, message, params);
}

type Verdict = Record<string, unknown>;

function asObj(value: unknown): Record<string, unknown> {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : {};
}

const INSTALL_HINT =
  "说话人分离模型还没放好：把 pyannote 分割模型与说话人嵌入模型" +
  "（ONNX）放到数据目录 voice/models/ 下，并用环境变量 " +
  "JARVIS_DIARIZATION_SEGMENTATION_MODEL / " +
  "JARVIS_DIARIZATION_EMBEDDING_MODEL 分别指向两个文件，" +
  "重启后即可用。模型文件不随安装包带走。";
const NOTE_ON = "说话人分离离线本机跑，录音不送上云。";
const NOTE_OFF = "说话人分离模型还没放好，当前不可用（不猜说话人）。";

function raiseSource(source: unknown): Verdict {
  return { action: "raise", source: String(source) };
}

function modelPathOp(params: Record<string, unknown>): Verdict {
  if (params.error_source) return raiseSource(params.error_source);
  if (params.is_file === true && params.size_positive === true) {
    return {
      action: params.configured_present === true
        ? "return_configured"
        : "return_default",
    };
  }
  return { action: "return_none" };
}

function engineOp(params: Record<string, unknown>): Verdict {
  if (params.error_source) return raiseSource(params.error_source);
  return {
    action: "done",
    engine: params.import_error !== true &&
      params.hasattr_result === true,
  };
}

function statusOp(params: Record<string, unknown>): Verdict {
  if (params.error_source) return raiseSource(params.error_source);
  const available = params.available_bool === true;
  return {
    action: "done",
    available,
    engine: params.engine_truthy_again === true ? "sherpa-onnx" : null,
    segmentation_model_ready: params.seg_none !== true,
    embedding_model_ready: params.emb_none !== true,
    install_hint: available ? "" : INSTALL_HINT,
    note: available ? NOTE_ON : NOTE_OFF,
  };
}

function diarizeOp(params: Record<string, unknown>): Verdict {
  const phase = params.phase;
  if (phase === "gate") {
    if (params.error_source) return raiseSource(params.error_source);
    if (params.data_empty === true) return { action: "raise_empty" };
    if (params.too_big === true) return { action: "raise_too_big" };
    if (params.num_zero === true || params.num_below === true) {
      return { action: "raise_num" };
    }
    return { action: "ok" };
  }
  if (phase === "available") {
    if (params.error_source) return raiseSource(params.error_source);
    if (params.available_truthy !== true) {
      return { action: "raise_unavailable", install_hint: INSTALL_HINT };
    }
    return { action: "ok" };
  }
  if (phase === "engine") {
    if (params.error_source) return raiseSource(params.error_source);
    return { action: "ok" };
  }
  return fail("bad_phase", `unknown diarize phase: ${String(phase)}`);
}

function turnOp(params: Record<string, unknown>): Verdict {
  const phase = params.phase;
  if (phase === "condition") {
    if (params.error_source) return raiseSource(params.error_source);
    const keep = Number(params.end_repr) > Number(params.start_repr);
    return { action: keep ? "keep" : "drop" };
  }
  if (phase === "finish") {
    if (params.error_source) return raiseSource(params.error_source);
    return { action: "append" };
  }
  return fail("bad_phase", `unknown turn phase: ${String(phase)}`);
}

// Exact numeric facts: "i:<decimal>" or "f:<float repr>".
type NumFact = { kind: "int"; value: bigint } | {
  kind: "float";
  value: number;
};

function parseFact(raw: unknown): NumFact {
  const text = String(raw ?? "f:0");
  if (text.startsWith("i:")) {
    return { kind: "int", value: BigInt(text.slice(2)) };
  }
  return { kind: "float", value: Number(text.slice(2)) };
}

function factText(fact: NumFact): string {
  return fact.kind === "int"
    ? `i:${fact.value.toString()}`
    : `f:${String(fact.value)}`;
}

// Exact comparison, Python semantics: nan compares
// false against everything (returns null here).
function compareFacts(a: NumFact, b: NumFact): number | null {
  if (a.kind === "int" && b.kind === "int") {
    return a.value < b.value ? -1 : a.value > b.value ? 1 : 0;
  }
  if (a.kind === "float" && b.kind === "float") {
    if (Number.isNaN(a.value) || Number.isNaN(b.value)) return null;
    return a.value < b.value ? -1 : a.value > b.value ? 1 : 0;
  }
  const intFact = (a.kind === "int" ? a : b) as {
    kind: "int";
    value: bigint;
  };
  const floatFact = (a.kind === "float" ? a : b) as {
    kind: "float";
    value: number;
  };
  if (Number.isNaN(floatFact.value)) return null;
  let cmp: number;
  if (floatFact.value === Infinity) {
    cmp = -1;
  } else if (floatFact.value === -Infinity) {
    cmp = 1;
  } else if (Number.isInteger(floatFact.value)) {
    const asBig = BigInt(floatFact.value);
    cmp = intFact.value < asBig ? -1 : intFact.value > asBig ? 1 : 0;
  } else {
    const floor = BigInt(Math.floor(floatFact.value));
    cmp = intFact.value <= floor ? -1 : 1;
  }
  return a.kind === "int" ? cmp : -cmp;
}

// Python min(a, b) / max(a, b): the second wins
// only on a strict comparison, so a leading nan
// (or any nan comparison) keeps the first.
function minFact(a: NumFact, b: NumFact): NumFact {
  const cmp = compareFacts(b, a);
  return cmp !== null && cmp < 0 ? b : a;
}

function maxFact(a: NumFact, b: NumFact): NumFact {
  const cmp = compareFacts(b, a);
  return cmp !== null && cmp > 0 ? b : a;
}

function subtractFacts(a: NumFact, b: NumFact): NumFact | "overflow" {
  if (a.kind === "int" && b.kind === "int") {
    return { kind: "int", value: a.value - b.value };
  }
  const toFloat = (fact: NumFact): number | "overflow" => {
    if (fact.kind === "float") return fact.value;
    const converted = Number(fact.value);
    return Number.isFinite(converted) ? converted : "overflow";
  };
  const left = toFloat(a);
  const right = toFloat(b);
  if (left === "overflow" || right === "overflow") return "overflow";
  return { kind: "float", value: left - right };
}

function assignOp(params: Record<string, unknown>): Verdict {
  const phase = params.phase;
  if (phase === "error") {
    return raiseSource(params.error_source ?? "unknown");
  }
  if (phase === "segment") {
    if (params.error_source) return raiseSource(params.error_source);
    return {
      action: "append",
      speaker_source: params.has_best === true ? "best" : "none",
    };
  }
  if (phase === "turn") {
    if (params.error_source) return raiseSource(params.error_source);
    if (params.local === true) {
      // Evil-operand narrowing: selection stayed
      // local; the core still gates the turn.
      return {
        action: "turn",
        improved: params.improved === true,
        best: String(params.best ?? "f:0"),
        overlap: String(params.overlap ?? "f:0"),
      };
    }
    const best = parseFact(params.best);
    const overlap = subtractFacts(
      minFact(parseFact(params.seg_end), parseFact(params.turn_end)),
      maxFact(parseFact(params.seg_start), parseFact(params.turn_start)),
    );
    if (overlap === "overflow") return { action: "raise_overflow" };
    const cmp = compareFacts(overlap, best);
    const improved = cmp !== null && cmp > 0;
    return {
      action: "turn",
      improved,
      best: factText(improved ? overlap : best),
      overlap: factText(overlap),
    };
  }
  return fail("bad_phase", `unknown assign phase: ${String(phase)}`);
}

export interface DiarizationRequest {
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

export function dispatchDiarization(
  request: DiarizationRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.diarization_space_id);
  switch (request.method) {
    case "model_path":
      return modelPathOp(params);
    case "engine":
      return engineOp(params);
    case "status":
      return statusOp(params);
    case "diarize":
      return diarizeOp(params);
    case "turn":
      return turnOp(params);
    case "assign":
      return assignOp(params);
    default:
      return fail(
        "unknown_method",
        `unknown diarization method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as DiarizationRequest;
    process.stdout.write(
      JSON.stringify({ ok: true, result: dispatchDiarization(request) }),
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
