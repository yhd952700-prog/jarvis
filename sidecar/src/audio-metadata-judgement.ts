// Music audio-metadata judgement core: the
// deterministic verdicts behind the local audio
// metadata surface (parse_audio_metadata /
// AudioMetadata in src/music/metadata.py, exported
// through src/music/__init__.py) -- extension
// dispatch and missing/unsupported refusal, WAV
// wave.Error/EOFError mapping and duration
// (frames/rate with Python numeric semantics), and
// MP3 ID3v2.3/v2.4 tag walking (syncsafe tag and
// v2.4 frame lengths, padding termination,
// TIT2/TPE1/TALB text-frame selection, short
// frames never assigned) with ID3 text decoding
// (latin-1 / utf-16 / utf-16-be / utf-8, Python
// errors="replace" and strip semantics). The
// former Python judgement in src/music/metadata.py
// is deleted; this core is the ONE authority. It
// stores nothing and reads nothing -- Python probes
// only (Path/is_file/suffix-lower facts, stdlib
// wave getter values and error kind, file bytes)
// and extracts typed facts. Error message text
// never crosses IPC; the Python adapter refills the
// exact old ValueError / TypeError / OverflowError
// / ZeroDivisionError locally per this verdict. A
// core outage fails closed: no verdict is
// fabricated.
//
// Provenance: validator judgement form after
// Paperclip (MIT, commit
// 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
// packages/shared/src/validators/*; packages/shared
// package.json license=MIT, root LICENSE MIT; no
// enterprise/ee/AGPL/BSL/SSPL paths), upstream not
// checked out or copied; see sidecar/NOTICE.md and
// compliance/DUAL-ENGINE-SBOM.json.
//
// JARVIS adaptations, registered not hidden:
// Python probe execution stays Python (pathlib,
// stdlib wave -- the mature stdlib WAV reader, no
// second WAV parser here); only typed facts enter
// IPC. Quirks preserved: a tagless MP3 is accepted
// with empty fields, an ID3 major other than 3/4 is
// refused, frame payloads cut short by the tag end
// are not assigned but the walk still advances by
// the declared frame size, later text frames
// overwrite earlier ones, unknown text encodings
// decode to empty, and a falsy WAV frame rate
// yields duration None instead of dividing.
// Unknown methods and malformed facts are refused,
// never faked.
//
// Space guard layer + JSON dispatch are the JARVIS
// seam: audio files are not bound to a Space, so
// calls travel under the global_legacy envelope; a
// payload claiming a Space must claim the envelope
// Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class AudioMetadataCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "AudioMetadataCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new AudioMetadataCoreError(reason, message, params);
}

type Verdict = Record<string, unknown>;

function asObj(value: unknown): Record<string, unknown> {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : {};
}

function badFacts(fact: string): never {
  return fail(
    "bad_facts", `audio metadata fact ${fact} is not valid`);
}

function judgeDispatch(
  params: Record<string, unknown>,
): Verdict {
  if (typeof params.is_file !== "boolean") {
    return badFacts("is_file");
  }
  if (!params.is_file) return { action: "not_found" };
  if (typeof params.suffix_lower !== "string") {
    return badFacts("suffix_lower");
  }
  if (params.suffix_lower === ".wav") return { action: "wav" };
  if (params.suffix_lower === ".mp3") return { action: "mp3" };
  return { action: "unsupported" };
}

interface NumFact {
  kind: string;
  text: string;
  typeName: string;
}

const NUM_KINDS = new Set([
  "bool", "int", "float", "str", "none", "other",
]);

function numFact(
  params: Record<string, unknown>,
  name: string,
): NumFact {
  const raw = asObj(params[name]);
  if (typeof raw.kind !== "string" || !NUM_KINDS.has(raw.kind)) {
    return badFacts(name);
  }
  if (typeof raw.type_name !== "string" || !raw.type_name) {
    return badFacts(name);
  }
  const text = raw.text === undefined ? "" : raw.text;
  if (typeof text !== "string") return badFacts(name);
  if (raw.kind === "int" || raw.kind === "bool") {
    if (!/^-?0x[0-9a-f]+$/.test(text)) return badFacts(name);
  }
  if (raw.kind === "float" && !text) return badFacts(name);
  return { kind: raw.kind, text, typeName: raw.type_name };
}

function isNumeric(fact: NumFact): boolean {
  return fact.kind === "bool" || fact.kind === "int"
    || fact.kind === "float";
}

function intValue(fact: NumFact): bigint {
  return fact.text.startsWith("-")
    ? -BigInt(fact.text.slice(1))
    : BigInt(fact.text);
}

function floatValue(fact: NumFact): number {
  // Python repr texts: inf / -inf / nan parse via Number
  // only after mapping; finite reprs parse exactly.
  if (fact.text === "inf") return Infinity;
  if (fact.text === "-inf") return -Infinity;
  if (fact.text === "nan") return NaN;
  const value = Number(fact.text);
  if (Number.isNaN(value)) return badFacts("float_text");
  return value;
}

function intToDouble(value: bigint): number {
  // Python int -> float conversion, correctly rounded;
  // Infinity marks the OverflowError case.
  if (value === 0n) return 0;
  const sign = value < 0n ? -1 : 1;
  const abs = value < 0n ? -value : value;
  // Decimal-string parse is correctly rounded;
  // overflow stays Infinity.
  return sign * Number(abs.toString());
}

function ratioToDouble(p: bigint, d: bigint): number {
  // Correctly rounded p/d like Python integer true
  // division, via an 800-significant-digit decimal
  // quotient that JS parses with correct rounding.
  // Infinity marks the OverflowError case.
  const sign = (p < 0n) !== (d < 0n) ? -1 : 1;
  if (p === 0n) return sign * 0;
  const ap = p < 0n ? -p : p;
  const ad = d < 0n ? -d : d;
  let scale = 800 - (ap.toString().length - ad.toString().length);
  let q: bigint;
  if (scale >= 0) {
    q = (ap * 10n ** BigInt(scale)) / ad;
  } else {
    q = ap / (ad * 10n ** BigInt(-scale));
  }
  while (q < 10n ** 799n) {
    q = (ap * 10n ** BigInt(scale + 1)) / ad;
    scale += 1;
  }
  const value = Number(`${q.toString()}e${-scale}`);
  return sign * value;
}

function durationText(value: number): string {
  if (Number.isNaN(value)) return "nan";
  if (value === Infinity) return "inf";
  if (value === -Infinity) return "-inf";
  if (Object.is(value, -0)) return "-0.0";
  return String(value);
}

function judgeWavDuration(
  params: Record<string, unknown>,
): Verdict {
  const frames = numFact(params, "frames");
  const rate = numFact(params, "rate");
  if (typeof params.rate_truthy !== "boolean") {
    return badFacts("rate_truthy");
  }
  if (!params.rate_truthy) {
    return { duration_text: null };
  }
  if (!isNumeric(frames) || !isNumeric(rate)) {
    return fail(
      "type_error_div",
      "unsupported operand types for division");
  }
  const framesFloat = frames.kind === "float";
  const rateFloat = rate.kind === "float";
  if (!framesFloat && !rateFloat) {
    const divisor = intValue(rate);
    if (divisor === 0n) {
      return fail("zero_division", "division by zero");
    }
    const value = ratioToDouble(intValue(frames), divisor);
    if (!Number.isFinite(value)) {
      return fail(
        "overflow_division",
        "integer division result too large");
    }
    return { duration_text: durationText(value) };
  }
  const framesNum = framesFloat
    ? floatValue(frames)
    : intToDouble(intValue(frames));
  const rateNum = rateFloat
    ? floatValue(rate)
    : intToDouble(intValue(rate));
  if (!framesFloat && !Number.isFinite(framesNum)) {
    return fail(
      "overflow_convert", "int too large to convert");
  }
  if (!rateFloat && !Number.isFinite(rateNum)) {
    return fail(
      "overflow_convert", "int too large to convert");
  }
  if (rateNum === 0) {
    return fail(
      "zero_division_float", "float division by zero");
  }
  return { duration_text: durationText(framesNum / rateNum) };
}

function judgeWavFinal(
  params: Record<string, unknown>,
): Verdict {
  numFact(params, "channels");
  return { format: "wav" };
}

function judgeWavError(
  params: Record<string, unknown>,
): Verdict {
  if (params.error_kind !== "wave_error"
      && params.error_kind !== "eof_error") {
    return badFacts("error_kind");
  }
  return { action: "not_readable_wav" };
}

const TEXT_FRAMES: Record<string, string> = {
  TIT2: "title",
  TPE1: "artist",
  TALB: "album",
};

// Python str.strip() whitespace set.
const PY_SPACE = new Set([
  0x09, 0x0a, 0x0b, 0x0c, 0x0d, 0x1c, 0x1d, 0x1e, 0x1f,
  0x20, 0x85, 0xa0, 0x1680, 0x2000, 0x2001, 0x2002,
  0x2003, 0x2004, 0x2005, 0x2006, 0x2007, 0x2008,
  0x2009, 0x200a, 0x2028, 0x2029, 0x202f, 0x205f,
  0x3000,
]);

function stripPy(text: string): string {
  const chars = [...text];
  let start = 0;
  let end = chars.length;
  while (start < end && chars[start] === "\x00") start += 1;
  while (end > start && chars[end - 1] === "\x00") end -= 1;
  while (start < end
      && PY_SPACE.has(chars[start].codePointAt(0) as number)) {
    start += 1;
  }
  while (end > start
      && PY_SPACE.has(chars[end - 1].codePointAt(0) as number)) {
    end -= 1;
  }
  return chars.slice(start, end).join("");
}

function decodeUtf8Replace(bytes: number[]): string {
  // CPython utf-8 errors="replace": maximal valid
  // subpart of an ill-formed sequence becomes one
  // U+FFFD, with the restricted second-byte ranges
  // for E0/ED/F0/F4.
  let out = "";
  let i = 0;
  while (i < bytes.length) {
    const b0 = bytes[i];
    if (b0 < 0x80) {
      out += String.fromCodePoint(b0);
      i += 1;
      continue;
    }
    let need = 0;
    let lo = 0x80;
    let hi = 0xbf;
    let cp = 0;
    if (b0 >= 0xc2 && b0 <= 0xdf) {
      need = 1; cp = b0 & 0x1f;
    } else if (b0 === 0xe0) {
      need = 2; lo = 0xa0; cp = b0 & 0x0f;
    } else if (b0 >= 0xe1 && b0 <= 0xec) {
      need = 2; cp = b0 & 0x0f;
    } else if (b0 === 0xed) {
      need = 2; hi = 0x9f; cp = b0 & 0x0f;
    } else if (b0 >= 0xee && b0 <= 0xef) {
      need = 2; cp = b0 & 0x0f;
    } else if (b0 === 0xf0) {
      need = 3; lo = 0x90; cp = b0 & 0x07;
    } else if (b0 >= 0xf1 && b0 <= 0xf3) {
      need = 3; cp = b0 & 0x07;
    } else if (b0 === 0xf4) {
      need = 3; hi = 0x8f; cp = b0 & 0x07;
    } else {
      out += "\ufffd";
      i += 1;
      continue;
    }
    let consumed = 1;
    let valid = true;
    for (let k = 0; k < need; k += 1) {
      const b = bytes[i + 1 + k];
      const kLo = k === 0 ? lo : 0x80;
      const kHi = k === 0 ? hi : 0xbf;
      if (b === undefined || b < kLo || b > kHi) {
        valid = false;
        break;
      }
      cp = (cp << 6) | (b & 0x3f);
      consumed += 1;
    }
    if (valid) {
      out += String.fromCodePoint(cp);
      i += 1 + need;
    } else {
      out += "\ufffd";
      i += consumed;
    }
  }
  return out;
}

function decodeUtf16Replace(
  bytes: number[],
  bigEndian: boolean,
  bomAware: boolean,
): string {
  let start = 0;
  let be = bigEndian;
  if (bomAware && bytes.length >= 2) {
    if (bytes[0] === 0xff && bytes[1] === 0xfe) {
      be = false;
      start = 2;
    } else if (bytes[0] === 0xfe && bytes[1] === 0xff) {
      be = true;
      start = 2;
    }
  }
  const units: number[] = [];
  let i = start;
  for (; i + 1 < bytes.length; i += 2) {
    units.push(be
      ? (bytes[i] << 8) | bytes[i + 1]
      : bytes[i] | (bytes[i + 1] << 8));
  }
  let out = "";
  for (let k = 0; k < units.length; k += 1) {
    const unit = units[k];
    if (unit >= 0xd800 && unit <= 0xdbff) {
      const next = units[k + 1];
      if (next !== undefined
          && next >= 0xdc00 && next <= 0xdfff) {
        out += String.fromCodePoint(
          0x10000 + ((unit - 0xd800) << 10) + (next - 0xdc00));
        k += 1;
      } else {
        out += "\ufffd";
      }
    } else if (unit >= 0xdc00 && unit <= 0xdfff) {
      out += "\ufffd";
    } else {
      out += String.fromCharCode(unit);
    }
  }
  if (i < bytes.length) {
    // CPython merges a cut-short trailing byte into
    // the replacement for a final lone high surrogate.
    const last = units[units.length - 1];
    if (!(last !== undefined && last >= 0xd800 && last <= 0xdbff)) {
      out += "\ufffd";
    }
  }
  return out;
}

function decodeId3Text(payload: number[]): string {
  if (payload.length === 0) return "";
  const encoding = payload[0];
  const raw = payload.slice(1);
  let text: string;
  if (encoding === 0) {
    text = raw.map((b) => String.fromCodePoint(b)).join("");
  } else if (encoding === 1) {
    text = decodeUtf16Replace(raw, false, true);
  } else if (encoding === 2) {
    text = decodeUtf16Replace(raw, true, false);
  } else if (encoding === 3) {
    text = decodeUtf8Replace(raw);
  } else {
    return "";
  }
  return stripPy(text);
}

function judgeMp3(params: Record<string, unknown>): Verdict {
  const raw = params.data_bytes;
  if (!Array.isArray(raw)) return badFacts("data_bytes");
  for (const byte of raw) {
    if (!Number.isInteger(byte) || byte < 0 || byte > 255) {
      return badFacts("data_bytes");
    }
  }
  const data = raw as number[];
  const meta: Record<string, string> = {
    format: "mp3", title: "", artist: "", album: "",
  };
  if (data.length < 10
      || data[0] !== 0x49 || data[1] !== 0x44
      || data[2] !== 0x33) {
    return meta;
  }
  const major = data[3];
  if (major !== 3 && major !== 4) {
    return fail(
      "unsupported_major",
      `unsupported ID3v2 major major=${major}`,
      { major });
  }
  let size = 0;
  for (let k = 6; k < 10; k += 1) {
    size = (size << 7) | (data[k] & 0x7f);
  }
  let pos = 10;
  const end = Math.min(10 + size, data.length);
  while (pos + 10 <= end) {
    const frameId = String.fromCharCode(
      data[pos], data[pos + 1], data[pos + 2], data[pos + 3]);
    if (data[pos] === 0 && data[pos + 1] === 0
        && data[pos + 2] === 0 && data[pos + 3] === 0) {
      break;
    }
    // Old padding test: frame_id.strip(b"\x00") == b"",
    // i.e. every frame-id byte is NUL (checked above).
    let frameSize: number;
    if (major === 4) {
      frameSize = 0;
      for (let k = 0; k < 4; k += 1) {
        frameSize = (frameSize << 7) | (data[pos + 4 + k] & 0x7f);
      }
    } else {
      frameSize = data[pos + 4] * 0x1000000
        + data[pos + 5] * 0x10000
        + data[pos + 6] * 0x100
        + data[pos + 7];
    }
    const payload = data.slice(pos + 10, pos + 10 + frameSize);
    const field = TEXT_FRAMES[frameId];
    if (field && payload.length === frameSize) {
      meta[field] = decodeId3Text(payload);
    }
    pos += 10 + frameSize;
  }
  return meta;
}

function judge(
  method: string,
  params: Record<string, unknown>,
): Verdict {
  if (method === "dispatch") return judgeDispatch(params);
  if (method === "wav_duration") {
    return judgeWavDuration(params);
  }
  if (method === "wav_final") return judgeWavFinal(params);
  if (method === "wav_error") return judgeWavError(params);
  if (method === "mp3") return judgeMp3(params);
  return fail(
    "unknown_method", `unknown audio metadata method: ${method}`);
}

export interface AudioMetadataRequest {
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

export function dispatchAudioMetadata(
  request: AudioMetadataRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.metadata_space_id);
  return judge(String(request.method), params);
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as AudioMetadataRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true, result: dispatchAudioMetadata(request),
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
