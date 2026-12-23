// Byte-format judgement core: the deterministic
// verdicts behind format_byte_size in
// src/common/byte_format.py -- the decimals gate
// (non-bool int in 0..6), the value gate (non-bool
// int/float, finite and non-negative after the
// float() probe), the 1024-base unit selection
// (rich pick_unit_and_suffix log-magnitude form,
// units B..EB / B..EiB), the places selection
// (integer_bytes zeroes B places) and the
// fixed-point rendering (Python format half-even
// on the exact binary quotient). The former
// Python judgement is deleted; this core is the
// ONE authority. It stores nothing and reads
// nothing -- Python keeps the probes (isinstance
// kinds, the float() coercion, binary/integer
// truthiness, in the old order, staged so a
// failing gate never probes later operands) as
// the data plane, passing typed facts only
// (kinds, exact decimal strings, probe error
// source); error message text is refilled locally
// from the verdict returned here. A probe
// exception is re-raised locally from the source
// this core selects in the old evaluation order.
// A core outage fails closed and no byte-format
// verdict is fabricated. Cold path only: a few
// judgements per human-readable size rendering,
// never a per-byte loop.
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
// byte-size contract, moved here verbatim.
// Quirks preserved: decimals is gated before the
// value is probed; bool decimals/value are
// rejected although bool is an int; a huge int
// value raises the float() OverflowError
// verbatim; the unit magnitude is
// int(log(int(number), 1024)) in the rich form,
// so 2**50-1 picks PB (log rounds up) rather
// than 1024.00 TB, and a magnitude past EB/EiB
// raises the old list IndexError form; places
// are zero only for integer_bytes at unit B;
// rendering rounds half-even on the exact binary
// value like Python format (2.5 -> "2" at zero
// places), not JS toFixed half-up. Narrowing
// registered: evil float/truthiness probes keep
// their Python probes locally in the old order;
// this core selects the error source / verdict
// form for the extracted facts; the coerced
// number is an exact double, so it crosses as a
// decimal string, and rich is no longer imported
// on this path (its unit pick lives here).
//
// Space guard layer + JSON dispatch are the
// JARVIS seam: judgement travels under the
// global_legacy envelope (byte-size rules are
// owner-global and no Space data crosses); a
// payload claiming a Space must claim the
// envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class ByteFormatCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "ByteFormatCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new ByteFormatCoreError(reason, message, params);
}

type Verdict = Record<string, unknown>;

function asObj(value: unknown): Record<string, unknown> {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : {};
}

const DECIMAL_UNITS = ["B", "KB", "MB", "GB", "TB", "PB", "EB"];
const BINARY_UNITS = ["B", "KiB", "MiB", "GiB", "TiB", "PiB", "EiB"];

function decimalsGate(params: Record<string, unknown>): Verdict {
  if (params.decimals_kind !== "int") {
    return { action: "error", error_key: "decimals" };
  }
  const text = String(params.decimals_text ?? "");
  if (!/^-?\d+$/.test(text)) {
    return { action: "error", error_key: "decimals" };
  }
  const value = BigInt(text);
  if (value < 0n || value > 6n) {
    return { action: "error", error_key: "decimals" };
  }
  return { action: "proceed", decimals: Number(value) };
}

function valueGate(params: Record<string, unknown>): Verdict {
  if (params.error_source) {
    return { action: "raise", source: String(params.error_source) };
  }
  if (params.value_kind !== "number") {
    return { action: "error", error_key: "value_type" };
  }
  const number = Number(params.number_text);
  if (!Number.isFinite(number) || number < 0) {
    return { action: "error", error_key: "value_range" };
  }
  return { action: "proceed" };
}

// Python format(q, ".<places>f"): round half-even on
// the exact binary value of q. q is finite and
// non-negative here. Exact rational via BigInt:
// q = mantissa * 2^exp2, scaled by 10^places.
function formatFixedHalfEven(q: number, places: number): string {
  const view = new DataView(new ArrayBuffer(8));
  view.setFloat64(0, q);
  const bits = view.getBigUint64(0);
  const expField = Number((bits >> 52n) & 0x7ffn);
  const frac = bits & ((1n << 52n) - 1n);
  let mantissa: bigint;
  let exp2: number;
  if (expField === 0) {
    mantissa = frac;
    exp2 = -1074;
  } else {
    mantissa = frac | (1n << 52n);
    exp2 = expField - 1075;
  }
  // scaled = q * 10^places = mantissa * 5^places * 2^(exp2+places)
  let numerator = mantissa * 5n ** BigInt(places);
  const shift = exp2 + places;
  let rounded: bigint;
  if (shift >= 0) {
    rounded = numerator << BigInt(shift);
  } else {
    const denom = 1n << BigInt(-shift);
    const quotient = numerator / denom;
    const remainder = numerator % denom;
    const twice = remainder * 2n;
    if (twice > denom || (twice === denom && quotient % 2n === 1n)) {
      rounded = quotient + 1n;
    } else {
      rounded = quotient;
    }
    numerator = rounded;
  }
  const sign = Object.is(q, -0) ? "-" : "";
  let digits = rounded.toString();
  if (places === 0) return `${sign}${digits}`;
  digits = digits.padStart(places + 1, "0");
  return `${sign}${digits.slice(0, -places)}.${digits.slice(-places)}`;
}

function pickUnit(params: Record<string, unknown>): {
  unit: string;
  magnitude: number;
} | null {
  const number = Number(params.number_text);
  const units =
    params.binary_truthy === true ? BINARY_UNITS : DECIMAL_UNITS;
  const whole = Math.floor(number);
  // rich pick_unit_and_suffix: magnitude =
  // int(log(size, base)) if size else 0, size == 1
  // also lands on the first suffix.
  const magnitude =
    whole === 0
      ? 0
      : Math.trunc(Math.log(whole) / Math.log(1024));
  if (magnitude >= units.length) return null;
  return { unit: units[magnitude], magnitude };
}

function unitGate(params: Record<string, unknown>): Verdict {
  if (params.error_source) {
    return { action: "raise", source: String(params.error_source) };
  }
  // Staged before the integer_bytes truthiness probe
  // (old order: pick first, places after), so an
  // index error never probes that operand.
  return pickUnit(params)
    ? { action: "proceed" }
    : { action: "error", error_key: "index" };
}

function renderGate(params: Record<string, unknown>): Verdict {
  if (params.error_source) {
    return { action: "raise", source: String(params.error_source) };
  }
  const picked = pickUnit(params);
  if (!picked) return { action: "error", error_key: "index" };
  const number = Number(params.number_text);
  const decimals = Number(params.decimals);
  const divisor = 1024 ** picked.magnitude;
  const zeroPlaces =
    params.integer_truthy === true && picked.unit === "B";
  const places = zeroPlaces ? 0 : decimals;
  const text =
    `${formatFixedHalfEven(number / divisor, places)} ${picked.unit}`;
  return {
    action: "formatted",
    text,
    places_form: zeroPlaces ? "zero" : "decimals",
  };
}

export interface ByteFormatRequest {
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

export function dispatchByteFormat(
  request: ByteFormatRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.byte_format_space_id);
  switch (request.method) {
    case "byte_format_judgement":
      switch (params.phase) {
        case "decimals_gate":
          return decimalsGate(params);
        case "value_gate":
          return valueGate(params);
        case "unit_gate":
          return unitGate(params);
        case "render_gate":
          return renderGate(params);
        default:
          return fail(
            "bad_phase",
            `unknown byte format phase: ${String(params.phase)}`,
          );
      }
    default:
      return fail(
        "unknown_method",
        `unknown byte format method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as ByteFormatRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchByteFormat(request),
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
