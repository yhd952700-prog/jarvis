// Music MIDI judgement core: the deterministic
// verdicts behind the SMF surface (parse_midi /
// transpose_midi / MidiInfo statistics in
// src/music/midi.py, exported through
// src/music/__init__.py) -- MThd header acceptance
// (length, format, track count, division), MTrk
// bounds, variable-length quantities, running
// status, meta/sysex/channel event lengths and
// payload validity, note on/off pairing (FIFO per
// channel+pitch, velocity-zero off, unclosed notes
// held to the last tick), tempo-map duration
// integration, time-signature validity, transpose
// pitch range with the drum channel exempt, and note
// count / pitch min /
// pitch max / pitch histogram. The former Python
// judgement in src/music/midi.py is deleted; this
// core is the ONE authority. It stores nothing and
// reads nothing -- Python probes only (bytes-like
// kind, byte values, semitones zero equality and
// numeric kind/text, note pitch texts) and extracts
// typed facts. Error message text never crosses
// IPC; the Python adapter refills the exact old
// MidiError / IndexError / TypeError locally per
// this verdict. A core outage fails closed: no
// verdict is fabricated.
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
// Python probe execution stays Python; only typed
// facts enter IPC. Quirks preserved: track event
// payloads may run past the track end into the
// following bytes (only the file end bounds them),
// transpose walks without payload validation or
// track-end bounds (a pitch byte past the track
// end still transposes, a pitch byte past the file
// end is the old IndexError), transpose by zero
// still validates by parsing and returns the
// original object, unclosed notes sort in with the
// closed ones, tempo events past the last tick do
// not extend the duration, and duration terms use
// exact rational-to-double rounding like Python
// integer true division. Unknown methods and
// malformed facts are refused, never faked.
//
// Space guard layer + JSON dispatch are the JARVIS
// seam: MIDI bytes are not bound to a Space, so
// calls travel under the global_legacy envelope; a
// payload claiming a Space must claim the envelope
// Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class MidiCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "MidiCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new MidiCoreError(reason, message, params);
}

type Verdict = Record<string, unknown>;

function asObj(value: unknown): Record<string, unknown> {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : {};
}

function badFacts(fact: string): never {
  return fail("bad_facts", `midi fact ${fact} is not valid`);
}

const DEFAULT_TEMPO_US = 500000;

interface DataFact {
  kind: string;
  bytes: number[];
  nonempty: boolean;
}

function dataFact(params: Record<string, unknown>): DataFact {
  const kind = params.data_kind;
  if (kind !== "bytes" && kind !== "other") {
    return badFacts("data_kind");
  }
  if (kind === "other") {
    if (typeof params.data_nonempty !== "boolean") {
      return badFacts("data_nonempty");
    }
    return { kind, bytes: [], nonempty: params.data_nonempty };
  }
  const raw = params.data_bytes;
  if (!Array.isArray(raw)) return badFacts("data_bytes");
  for (const byte of raw) {
    if (!Number.isInteger(byte) || byte < 0 || byte > 255) {
      return badFacts("data_bytes");
    }
  }
  return { kind, bytes: raw as number[], nonempty: raw.length > 0 };
}

function midiFail(reason: string): never {
  return fail(reason, `midi judgement: ${reason}`);
}

function readVlq(
  data: number[],
  pos: number,
): { value: number; pos: number } {
  let value = 0;
  for (let i = 0; i < 5; i += 1) {
    if (pos >= data.length) midiFail("vlq_short");
    const byte = data[pos];
    pos += 1;
    value = value * 128 + (byte & 0x7f);
    if (!(byte & 0x80)) return { value, pos };
  }
  return midiFail("vlq_too_long");
}

interface Header {
  format: number;
  tracks: number;
  division: number;
  pos: number;
}

function parseHeader(data: DataFact): Header {
  const bytes = data.bytes;
  if (
    data.kind !== "bytes" || bytes.length < 14
    || bytes[0] !== 0x4d || bytes[1] !== 0x54
    || bytes[2] !== 0x68 || bytes[3] !== 0x64
  ) {
    midiFail("missing_mthd");
  }
  const u32 = (at: number) =>
    bytes[at] * 16777216 + bytes[at + 1] * 65536
    + bytes[at + 2] * 256 + bytes[at + 3];
  const u16 = (at: number) => bytes[at] * 256 + bytes[at + 1];
  const length = u32(4);
  const format = u16(8);
  const tracks = u16(10);
  const division = u16(12);
  if (length < 6) midiFail("mthd_too_small");
  if (division & 0x8000) midiFail("smpte_division");
  if (division === 0) midiFail("zero_division");
  return { format, tracks, division, pos: 8 + length };
}

function trackBounds(
  data: number[],
  pos: number,
  trackCount: number,
): Array<[number, number]> {
  const bounds: Array<[number, number]> = [];
  for (let i = 0; i < trackCount; i += 1) {
    if (
      pos + 8 > data.length || data[pos] !== 0x4d
      || data[pos + 1] !== 0x54 || data[pos + 2] !== 0x72
      || data[pos + 3] !== 0x6b
    ) {
      midiFail("missing_mtrk");
    }
    const size = data[pos + 4] * 16777216 + data[pos + 5] * 65536
      + data[pos + 6] * 256 + data[pos + 7];
    const start = pos + 8;
    const end = start + size;
    if (end > data.length) midiFail("mtrk_short");
    bounds.push([start, end]);
    pos = end;
  }
  return bounds;
}

interface TrackEvent {
  tick: number;
  status: number;
  payload: number[];
}

function iterTrackEvents(
  data: number[],
  start: number,
  end: number,
): TrackEvent[] {
  const events: TrackEvent[] = [];
  let pos = start;
  let tick = 0;
  let running: number | null = null;
  while (pos < end) {
    const delta = readVlq(data, pos);
    tick += delta.value;
    pos = delta.pos;
    if (pos >= end) midiFail("track_event_short");
    const byte = data[pos];
    let status: number;
    if (byte & 0x80) {
      status = byte;
      pos += 1;
      running = status < 0xf0 ? status : null;
    } else if (running !== null) {
      status = running;
    } else {
      return midiFail("running_status_without_prior");
    }
    if (status === 0xff) {
      if (pos >= end) midiFail("meta_event_short");
      const metaType = data[pos];
      pos += 1;
      const size = readVlq(data, pos);
      pos = size.pos;
      const payload = data.slice(pos, pos + size.value);
      if (payload.length !== size.value) {
        midiFail("meta_payload_short");
      }
      pos += size.value;
      events.push({ tick, status: 0xff, payload: [metaType, ...payload] });
    } else if (status === 0xf0 || status === 0xf7) {
      const size = readVlq(data, pos);
      pos = size.pos;
      const payload = data.slice(pos, pos + size.value);
      if (payload.length !== size.value) {
        midiFail("sysex_payload_short");
      }
      pos += size.value;
      events.push({ tick, status, payload });
    } else {
      const kind = status & 0xf0;
      const size = kind === 0xc0 || kind === 0xd0 ? 1 : 2;
      const payload = data.slice(pos, pos + size);
      if (
        payload.length !== size
        || payload.some((b) => (b & 0x80) !== 0)
      ) {
        midiFail("invalid_channel_payload");
      }
      pos += size;
      events.push({ tick, status, payload });
    }
  }
  return events;
}

function ratioToDouble(p: bigint, d: bigint): number {
  // Correctly rounded p/d for p >= 0, d > 0, like
  // Python integer true division.
  if (p === 0n) return 0;
  const bitLen = (v: bigint) => v.toString(2).length;
  let e = bitLen(p) - bitLen(d);
  const cmp = e >= 0
    ? (p < (d << BigInt(e)) ? -1 : 1)
    : ((p << BigInt(-e)) < d ? -1 : 1);
  if (cmp < 0) e -= 1;
  const shift = 52 - e;
  const num = shift >= 0 ? p << BigInt(shift) : p;
  const den = shift >= 0 ? d : d << BigInt(-shift);
  let q = num / den;
  const r = num % den;
  const twice = r * 2n;
  if (twice > den || (twice === den && (q & 1n) === 1n)) q += 1n;
  if (q === (1n << 53n)) {
    q >>= 1n;
    e += 1;
  }
  return Number(q) * 2 ** (e - 52);
}

interface Note {
  pitch: number;
  velocity: number;
  channel: number;
  start: number;
  duration: number;
}

function judgeParseData(data: DataFact): Verdict {
  if (!data.nonempty) midiFail("empty_data");
  const header = parseHeader(data);
  const bounds = trackBounds(data.bytes, header.pos, header.tracks);
  const tempoEvents: Array<[number, number]> = [[0, DEFAULT_TEMPO_US]];
  // Open entries are [startTick, velocity, pedalHeld].
  const open = new Map<string, Array<[number, number, boolean]>>();
  const openOrder: Array<[number, number, string]> = [];
  const pedalDown = new Set<number>();
  const notes: Note[] = [];
  let lastTick = 0;
  for (const [start, end] of bounds) {
    for (const event of iterTrackEvents(data.bytes, start, end)) {
      lastTick = Math.max(lastTick, event.tick);
      if (event.status === 0xff && event.payload[0] === 0x51) {
        // Tempo-sweep 2026-12-26: set-tempo is exactly 3
        // payload bytes and never zero (infinite BPM). A
        // malformed tempo refuses instead of being silently
        // ignored into the 120 BPM default duration.
        if (event.payload.length !== 4) {
          midiFail("invalid_tempo");
        }
        const tempoUs = event.payload[1] * 65536
          + event.payload[2] * 256 + event.payload[3];
        if (tempoUs === 0) midiFail("invalid_tempo");
        tempoEvents.push([event.tick, tempoUs]);
        continue;
      }
      if (event.status === 0xff && event.payload[0] === 0x58) {
        // Rhythm-sweep 2026-12-26: time signature is exactly
        // 4 payload bytes (nn dd cc bb) and beats per bar,
        // clocks per click and 32nds per quarter are never
        // zero. A malformed signature refuses instead of
        // being silently ignored like it was never written.
        if (
          event.payload.length !== 5
          || event.payload[1] === 0
          || event.payload[3] === 0
          || event.payload[4] === 0
        ) {
          midiFail("invalid_time_signature");
        }
        continue;
      }
      if (event.status === 0xff && event.payload[0] === 0x59) {
        // Melody-sweep 2026-12-26: key signature is exactly
        // 2 payload bytes (sf mi); sf is a signed sharps/
        // flats count in -7..7 and mi is major (0) or
        // minor (1). A malformed signature refuses instead
        // of being silently ignored like it was never
        // written.
        const sfByte = event.payload[1];
        const sharpsFlats = sfByte > 127 ? sfByte - 256 : sfByte;
        if (
          event.payload.length !== 3
          || sharpsFlats < -7
          || sharpsFlats > 7
          || (event.payload[2] !== 0 && event.payload[2] !== 1)
        ) {
          midiFail("invalid_key_signature");
        }
        continue;
      }
      const kind = event.status & 0xf0;
      const channel = event.status & 0x0f;
      if (kind === 0xb0 && event.payload[0] === 64) {
        // Harmony-sweep 2026-12-26: sustain pedal CC64,
        // down at value >=64. Note-offs while down hold
        // until the pedal lifts on that channel; ignoring
        // the pedal judged a sounding chord as ended at
        // key release.
        if (event.payload[1] >= 64) {
          pedalDown.add(channel);
        } else {
          pedalDown.delete(channel);
          for (const [openChannel, pitch, key] of openOrder) {
            if (openChannel !== channel) continue;
            const stack = open.get(key)!;
            for (let i = stack.length - 1; i >= 0; i -= 1) {
              if (!stack[i][2]) continue;
              const [startTick, velocity] = stack.splice(i, 1)[0];
              notes.push({
                pitch,
                velocity,
                channel,
                start: startTick,
                duration: Math.max(0, event.tick - startTick),
              });
            }
          }
        }
        continue;
      }
      if (kind === 0x90 && event.payload[1] > 0) {
        const key = `${channel}:${event.payload[0]}`;
        if (!open.has(key)) {
          open.set(key, []);
          openOrder.push([channel, event.payload[0], key]);
        }
        open.get(key)!.push([event.tick, event.payload[1], false]);
      } else if (
        kind === 0x80
        || (kind === 0x90 && event.payload[1] === 0)
      ) {
        const key = `${channel}:${event.payload[0]}`;
        const stack = open.get(key);
        if (stack && stack.length > 0) {
          // Rhythm-sweep 2026-12-26: tracks are walked in
          // file order but ticks are one timeline, so an
          // off can precede a same-pitch on from an earlier
          // track. Only an on that has already started can
          // close (earliest such first); an off before every
          // open on is an orphan, never a negative duration.
          let pick = -1;
          for (let i = 0; i < stack.length; i += 1) {
            if (!stack[i][2] && stack[i][0] <= event.tick
                && (pick < 0 || stack[i][0] < stack[pick][0])) {
              pick = i;
            }
          }
          if (pick >= 0 && pedalDown.has(channel)) {
            stack[pick][2] = true;
          } else if (pick >= 0) {
            const [startTick, velocity] = stack.splice(pick, 1)[0];
            notes.push({
              pitch: event.payload[0],
              velocity,
              channel,
              start: startTick,
              duration: event.tick - startTick,
            });
          }
        }
      }
    }
  }
  for (const [channel, pitch, key] of openOrder) {
    for (const [startTick, velocity] of open.get(key)!) {
      notes.push({
        pitch,
        velocity,
        channel,
        start: startTick,
        duration: Math.max(0, lastTick - startTick),
      });
    }
  }
  notes.sort((a, b) =>
    a.start - b.start || a.channel - b.channel || a.pitch - b.pitch);
  // Stable sort by tick only: within a tick, file order
  // decides and the last tempo wins. Sorting by tempo value
  // let the 120 BPM default override an explicit faster
  // tempo at tick 0 (tempo-sweep 2026-12-26).
  tempoEvents.sort((a, b) => a[0] - b[0]);
  let seconds = 0;
  let prevTick = tempoEvents[0][0];
  let prevTempo = tempoEvents[0][1];
  const term = (tick: number, tempo: number) => ratioToDouble(
    BigInt(tick - prevTick) * BigInt(tempo),
    BigInt(header.division),
  ) / 1000000;
  for (const [tick, tempo] of tempoEvents.slice(1)) {
    if (tick > lastTick) break;
    seconds += term(tick, prevTempo);
    prevTick = tick;
    prevTempo = tempo;
  }
  seconds += term(lastTick, prevTempo);
  return {
    format: header.format,
    track_count: header.tracks,
    ticks_per_quarter: header.division,
    notes: notes.map((n) => [
      n.pitch, n.velocity, n.channel, n.start, n.duration,
    ]),
    duration_seconds: seconds,
  };
}

function judgeParse(params: Record<string, unknown>): Verdict {
  return judgeParseData(dataFact(params));
}

function judgeTranspose(params: Record<string, unknown>): Verdict {
  const data = dataFact(params);
  if (typeof params.semi_is_zero !== "boolean") {
    return badFacts("semi_is_zero");
  }
  if (params.semi_is_zero) {
    judgeParseData(data);
    return { unchanged: true, patches: [] };
  }
  const semiKind = params.semi_kind;
  if (semiKind !== "int" && semiKind !== "float"
      && semiKind !== "other") {
    return badFacts("semi_kind");
  }
  let semiInt = 0n;
  let semiFloat = 0;
  if (semiKind === "int") {
    const text = params.semi_value_text;
    if (typeof text !== "string" || !/^-?\d+$/.test(text)) {
      return badFacts("semi_value_text");
    }
    semiInt = BigInt(text);
    if (semiInt === 0n) return badFacts("semi_is_zero");
  } else if (semiKind === "float") {
    const text = params.semi_text;
    if (typeof text !== "string" || text === "") {
      return badFacts("semi_text");
    }
    semiFloat = text === "nan" ? NaN
      : text === "inf" ? Infinity
      : text === "-inf" ? -Infinity
      : Number(text);
    if (Number.isNaN(semiFloat) && text !== "nan") {
      return badFacts("semi_text");
    }
  }
  const header = parseHeader(data);
  const bounds = trackBounds(data.bytes, header.pos, header.tracks);
  const bytes = data.bytes;
  const patches: Array<[number, number]> = [];
  for (const [start, end] of bounds) {
    let p = start;
    let running: number | null = null;
    while (p < end) {
      p = readVlq(bytes, p).pos;
      if (p >= bytes.length) midiFail("index_error");
      const byte = bytes[p];
      let status: number;
      if (byte & 0x80) {
        status = byte;
        p += 1;
        running = status < 0xf0 ? status : null;
      } else if (running !== null) {
        status = running;
      } else {
        return midiFail("running_status_without_prior");
      }
      if (status === 0xff) {
        p += 1;
        const size = readVlq(bytes, p);
        p = size.pos + size.value;
      } else if (status === 0xf0 || status === 0xf7) {
        const size = readVlq(bytes, p);
        p = size.pos + size.value;
      } else {
        const kind = status & 0xf0;
        const size = kind === 0xc0 || kind === 0xd0 ? 1 : 2;
        if (kind === 0x80 || kind === 0x90) {
          if ((status & 0x0f) !== 9) {
            if (p >= bytes.length) midiFail("index_error");
            const pitch = bytes[p];
            if (semiKind === "other") {
              return fail(
                "type_error_add",
                `midi judgement: type_error_add pitch=${pitch}`,
                { pitch },
              );
            }
            if (semiKind === "float") {
              const moved = pitch + semiFloat;
              if (!(moved >= 0 && moved <= 127)) {
                return fail(
                  "transpose_out_of_range",
                  `midi judgement: transpose_out_of_range pitch=${pitch}`,
                  { pitch },
                );
              }
              return fail(
                "type_error_assign",
                `midi judgement: type_error_assign pitch=${pitch}`,
                { pitch },
              );
            }
            const moved = BigInt(pitch) + semiInt;
            if (moved < 0n || moved > 127n) {
              return fail(
                "transpose_out_of_range",
                `midi judgement: transpose_out_of_range pitch=${pitch}`,
                { pitch },
              );
            }
            patches.push([p, Number(moved)]);
          }
        }
        p += size;
      }
    }
  }
  return { unchanged: false, patches };
}

function judgeStats(params: Record<string, unknown>): Verdict {
  const raw = params.pitch_texts;
  if (!Array.isArray(raw)) return badFacts("pitch_texts");
  const values: Array<{ text: string; num: number; big: bigint | null }> =
    [];
  for (const text of raw) {
    if (typeof text !== "string" || text === "") {
      return badFacts("pitch_texts");
    }
    if (text === "True" || text === "False") {
      const big = text === "True" ? 1n : 0n;
      values.push({ text, num: Number(big), big });
    } else if (/^-?\d+$/.test(text)) {
      values.push({ text, num: Number(text), big: BigInt(text) });
    } else {
      const num = text === "nan" ? NaN
        : text === "inf" ? Infinity
        : text === "-inf" ? -Infinity
        : Number(text);
      if (Number.isNaN(num) && text !== "nan") {
        return badFacts("pitch_texts");
      }
      values.push({ text, num, big: null });
    }
  }
  const cmp = (
    a: { num: number; big: bigint | null },
    b: { num: number; big: bigint | null },
  ) => {
    if (a.big !== null && b.big !== null) {
      return a.big < b.big ? -1 : a.big > b.big ? 1 : 0;
    }
    return a.num < b.num ? -1 : a.num > b.num ? 1 : 0;
  };
  let minText: string | null = null;
  let maxText: string | null = null;
  const hist = new Map<string, { text: string; count: number }>();
  for (const value of values) {
    if (minText === null
        || cmp(value, values.find((v) => v.text === minText)!) < 0) {
      minText = value.text;
    }
    if (maxText === null
        || cmp(value, values.find((v) => v.text === maxText)!) > 0) {
      maxText = value.text;
    }
    const key = value.big !== null
      ? `i:${value.big.toString()}`
      : Number.isInteger(value.num)
        && Math.abs(value.num) <= Number.MAX_SAFE_INTEGER
        ? `i:${BigInt(value.num).toString()}`
        : `f:${value.num}`;
    const entry = hist.get(key);
    if (entry) entry.count += 1;
    else hist.set(key, { text: value.text, count: 1 });
  }
  return {
    note_count: values.length,
    pitch_min_text: minText,
    pitch_max_text: maxText,
    histogram: [...hist.values()].map((e) => [e.text, e.count]),
  };
}

function judge(
  method: string,
  params: Record<string, unknown>,
): Verdict {
  if (method === "parse") return judgeParse(params);
  if (method === "transpose") return judgeTranspose(params);
  if (method === "stats") return judgeStats(params);
  return fail("unknown_method", `unknown midi method: ${method}`);
}

export interface MidiRequest {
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

export function dispatchMidi(
  request: MidiRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.midi_space_id);
  return judge(String(request.method), params);
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as MidiRequest;
    process.stdout.write(
      JSON.stringify({ ok: true, result: dispatchMidi(request) }),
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
