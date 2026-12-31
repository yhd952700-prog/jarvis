// Backup retention core: the backup retention judgement
// (only completed/verified backups are judged, sorted
// oldest first by timestamp with CPython timsort semantics;
// count-based retention removes the oldest excess past the
// cap, time-based retention removes backups strictly older
// than now minus max_age_days, both unions the two, an
// unknown policy type removes nothing; always_keep_full
// spares the newest full archive) as a deterministic
// verdict of original entry indices to remove. This core
// stores nothing and reads nothing -- Python keeps the
// backup registry, metadata, files and deletion as single
// truth and passes typed facts only: status/backup-type/
// policy enum strings, timestamp/cap/age/now numeric facts,
// the always-keep-full boolean. Backup ids, file paths,
// checksums, descriptions and parent ids never cross IPC;
// Python maps the returned indices back to ids locally.
//
// Upstream provenance: validator judgement form after
// Paperclip (MIT, commit
// 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77)
// packages/shared/src/validators/*. Directory-level
// licence: packages/shared/package.json declares
// "license": "MIT", covered by the repository root
// LICENSE (MIT); no upstream root NOTICE, and no
// enterprise/ee/AGPL/BSL/SSPL code in these paths. See
// sidecar/NOTICE.md and compliance/DUAL-ENGINE-SBOM.json.
//
// JARVIS adaptations, registered not hidden (carried over
// from the deleted Python judgement in
// src/backup/backup_manager.py _apply_retention_policy):
// the rules are JARVIS's own judgement, moved here
// verbatim so backup retention has ONE authority; the
// Python copy is deleted. Quirks preserved: plain-string
// enum values match like the str-Enum members did; the
// sort is CPython timsort on timestamps, nan included
// (run detection, galloping merges, binary insertion);
// a float or non-numeric count cap refuses when the cap
// is exceeded (Python sliced with a float / compared
// against a non-number and raised TypeError), a negative
// integer cap removes every completed backup, a nan cap
// removes none by count; timestamp comparisons follow
// Python cross-type rules (numbers with numbers, strings
// with strings, lists with lists, tuples with tuples by
// batch rank -- the string/list content itself never
// crosses IPC -- every other pairing refuses at the
// comparison that reaches it, in the sort, the time
// cutoff or the newest-full max), a lone completed
// backup under a count policy is judged without touching
// its timestamp; the newest-full spare is evaluated even
// when nothing would be removed, so its comparisons can
// still refuse; bool caps/ages count as 1/0. Sidecar
// unavailable fails closed in Python: pruning raises and
// deletes nothing, never a fabricated verdict.
//
// Space guard layer + JSON dispatch are the JARVIS seam:
// backup retention judgement is process-global judgement
// over already-read facts, so calls travel under the
// global_legacy envelope bucket; the signed envelope
// Space must match the params Space (enforced in
// server.ts), and a payload claiming a Space must claim
// the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class BackupRetentionCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;

  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "BackupRetentionCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new BackupRetentionCoreError(reason, message, params);
}

type Obj = Record<string, unknown>;

function asObj(value: unknown): Obj {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? (value as Obj)
    : {};
}

// Enum fact: {kind: "text", text} (the enum value string;
// a plain string matched the str-Enum member in Python)
// or {kind: "other"} (any other Python value, never equal
// to a known member; content never crosses).
function enumText(raw: unknown): string | null {
  const fact = asObj(raw);
  return fact.kind === "text" && typeof fact.text === "string"
    ? fact.text
    : null;
}

interface NumFact {
  value: number;
  integer: boolean;
  other: boolean;
}

// Numeric fact: {number: finite number, integer}, {special:
// "nan" | "inf" | "-inf", integer}, {bool: bool} (Python
// bool is int 1/0) or {other: true} (any non-numeric
// Python value, content never crosses). The integer flag
// preserves the Python int/float distinction the count
// slice depended on.
function numFact(raw: unknown): NumFact {
  const fact = asObj(raw);
  if (typeof fact.bool === "boolean") {
    return { value: fact.bool ? 1 : 0, integer: true, other: false };
  }
  if (fact.other === true) {
    return { value: 0, integer: false, other: true };
  }
  const integer = fact.integer === true;
  if (typeof fact.number === "number" && Number.isFinite(fact.number)) {
    return { value: fact.number, integer, other: false };
  }
  if (fact.special === "nan") {
    return { value: Number.NaN, integer, other: false };
  }
  if (fact.special === "inf") {
    return { value: Number.POSITIVE_INFINITY, integer, other: false };
  }
  if (fact.special === "-inf") {
    return { value: Number.NEGATIVE_INFINITY, integer, other: false };
  }
  return fail("invalid_fact", "numeric fact is malformed");
}

interface Entry {
  index: number;
  status: string | null;
  backupType: string | null;
  // Timestamp fact: numeric value for kind "num", batch
  // rank for kind "str" / "list" / "tuple" (rank -1 =
  // unrankable, comparison refuses), 0 otherwise.
  tsKind: string;
  ts: number;
}

// Python timestamp comparison: numbers compare with
// numbers, strings with strings, lists with lists,
// tuples with tuples (by batch rank); every other
// pairing raised TypeError in the deleted Python sort /
// cutoff / max, so it refuses here.
function tsLess(a: Entry, b: Entry): boolean {
  if (a.tsKind === b.tsKind) {
    if (a.tsKind === "num") return a.ts < b.ts;
    if (
      a.tsKind === "str" || a.tsKind === "list" || a.tsKind === "tuple"
    ) {
      if (a.ts < 0 || b.ts < 0) {
        return fail("invalid_fact", "timestamp fact is malformed");
      }
      return a.ts < b.ts;
    }
  }
  return fail("invalid_fact", "timestamp fact is malformed");
}

// CPython list.sort(key=timestamp) for entries, nan
// included: stable timsort with < comparisons on ts
// (same port as knowledge-gate.ts, keyed by entry ts).
const MIN_GALLOP = 7;

function gallopLeft(
  key: Entry,
  a: Entry[],
  base: number,
  len: number,
  hint: number,
): number {
  let lastOfs = 0;
  let ofs = 1;
  if (tsLess(key, a[base + hint])) {
    const maxOfs = hint + 1;
    while (ofs < maxOfs && tsLess(key, a[base + hint - ofs])) {
      lastOfs = ofs;
      ofs = (ofs << 1) + 1;
      if (ofs <= 0) ofs = maxOfs;
    }
    if (ofs > maxOfs) ofs = maxOfs;
    const tmp = lastOfs;
    lastOfs = hint - ofs + 1;
    ofs = hint - tmp + 1;
  } else {
    const maxOfs = len - hint;
    while (ofs < maxOfs && !tsLess(key, a[base + hint + ofs])) {
      lastOfs = ofs;
      ofs = (ofs << 1) + 1;
      if (ofs <= 0) ofs = maxOfs;
    }
    if (ofs > maxOfs) ofs = maxOfs;
    lastOfs += hint;
    ofs += hint;
  }
  while (lastOfs < ofs) {
    const mid = lastOfs + ((ofs - lastOfs) >> 1);
    if (tsLess(key, a[base + mid])) ofs = mid;
    else lastOfs = mid + 1;
  }
  return ofs;
}

function gallopRight(
  key: Entry,
  a: Entry[],
  base: number,
  len: number,
  hint: number,
): number {
  let lastOfs = 0;
  let ofs = 1;
  if (tsLess(a[base + hint], key)) {
    const maxOfs = len - hint;
    while (ofs < maxOfs && tsLess(a[base + hint + ofs], key)) {
      lastOfs = ofs;
      ofs = (ofs << 1) + 1;
      if (ofs <= 0) ofs = maxOfs;
    }
    if (ofs > maxOfs) ofs = maxOfs;
    lastOfs += hint;
    ofs += hint;
  } else {
    const maxOfs = hint + 1;
    while (ofs < maxOfs && !tsLess(a[base + hint - ofs], key)) {
      lastOfs = ofs;
      ofs = (ofs << 1) + 1;
      if (ofs <= 0) ofs = maxOfs;
    }
    if (ofs > maxOfs) ofs = maxOfs;
    const tmp = lastOfs;
    lastOfs = hint - ofs + 1;
    ofs = hint - tmp + 1;
  }
  while (lastOfs < ofs) {
    const mid = lastOfs + ((ofs - lastOfs) >> 1);
    if (tsLess(a[base + mid], key)) lastOfs = mid + 1;
    else ofs = mid;
  }
  return ofs;
}

interface SortState {
  a: Entry[];
  minGallop: number;
  stack: Array<{ start: number; len: number }>;
}

function mergeLo(
  state: SortState,
  base1: number,
  len1: number,
  base2: number,
  len2: number,
): void {
  const a = state.a;
  const tmp = a.slice(base1, base1 + len1);
  let dest = base1;
  let c1 = 0;
  let c2 = base2;
  a[dest++] = a[c2++];
  len2--;
  if (len2 === 0) {
    while (len1-- > 0) a[dest++] = tmp[c1++];
    return;
  }
  if (len1 === 1) {
    while (len2 > 0) {
      a[dest++] = a[c2++];
      len2--;
    }
    a[dest] = tmp[c1];
    return;
  }
  let minGallop = state.minGallop;
  for (;;) {
    let count1 = 0;
    let count2 = 0;
    for (;;) {
      if (tsLess(a[c2], tmp[c1])) {
        a[dest++] = a[c2++];
        count2++;
        count1 = 0;
        len2--;
        if (len2 === 0) {
          state.minGallop = minGallop < 1 ? 1 : minGallop;
          while (len1-- > 0) a[dest++] = tmp[c1++];
          return;
        }
      } else {
        a[dest++] = tmp[c1++];
        count1++;
        count2 = 0;
        len1--;
        if (len1 === 1) {
          state.minGallop = minGallop < 1 ? 1 : minGallop;
          while (len2 > 0) {
            a[dest++] = a[c2++];
            len2--;
          }
          a[dest] = tmp[c1];
          return;
        }
      }
      if ((count1 | count2) >= minGallop) break;
    }
    do {
      count1 = gallopLeft(a[c2], tmp, c1, len1, 0);
      if (count1 > 0) {
        for (let i = 0; i < count1; i++) a[dest++] = tmp[c1++];
        len1 -= count1;
        if (len1 === 1) {
          state.minGallop = minGallop < 1 ? 1 : minGallop;
          while (len2 > 0) {
            a[dest++] = a[c2++];
            len2--;
          }
          a[dest] = tmp[c1];
          return;
        }
        if (len1 === 0) {
          state.minGallop = minGallop < 1 ? 1 : minGallop;
          return;
        }
      }
      a[dest++] = a[c2++];
      len2--;
      if (len2 === 0) {
        state.minGallop = minGallop < 1 ? 1 : minGallop;
        while (len1-- > 0) a[dest++] = tmp[c1++];
        return;
      }
      count2 = gallopRight(tmp[c1], a, c2, len2, 0);
      if (count2 > 0) {
        for (let i = 0; i < count2; i++) a[dest++] = a[c2++];
        len2 -= count2;
        if (len2 === 0) {
          state.minGallop = minGallop < 1 ? 1 : minGallop;
          while (len1-- > 0) a[dest++] = tmp[c1++];
          return;
        }
      }
      a[dest++] = tmp[c1++];
      len1--;
      if (len1 === 1) {
        state.minGallop = minGallop < 1 ? 1 : minGallop;
        while (len2 > 0) {
          a[dest++] = a[c2++];
          len2--;
        }
        a[dest] = tmp[c1];
        return;
      }
      minGallop--;
    } while (count1 >= MIN_GALLOP || count2 >= MIN_GALLOP);
    if (minGallop < 0) minGallop = 0;
    minGallop += 2;
  }
}

function mergeHi(
  state: SortState,
  base1: number,
  len1: number,
  base2: number,
  len2: number,
): void {
  const a = state.a;
  const tmp = a.slice(base2, base2 + len2);
  let dest = base2 + len2 - 1;
  let c1 = base1 + len1 - 1;
  let c2 = len2 - 1;
  a[dest--] = a[c1--];
  len1--;
  if (len1 === 0) {
    while (len2-- > 0) a[dest--] = tmp[c2--];
    return;
  }
  if (len2 === 1) {
    dest -= len1;
    c1 -= len1;
    a.slice(c1 + 1, c1 + 1 + len1).forEach((v, i) => { a[dest + 1 + i] = v; });
    a[dest] = tmp[c2];
    return;
  }
  let minGallop = state.minGallop;
  for (;;) {
    let count1 = 0;
    let count2 = 0;
    for (;;) {
      if (tsLess(tmp[c2], a[c1])) {
        a[dest--] = a[c1--];
        count1++;
        count2 = 0;
        len1--;
        if (len1 === 0) {
          state.minGallop = minGallop < 1 ? 1 : minGallop;
          while (len2-- > 0) a[dest--] = tmp[c2--];
          return;
        }
      } else {
        a[dest--] = tmp[c2--];
        count2++;
        count1 = 0;
        len2--;
        if (len2 === 1) {
          state.minGallop = minGallop < 1 ? 1 : minGallop;
          dest -= len1;
          c1 -= len1;
          a.slice(c1 + 1, c1 + 1 + len1).forEach((v, i) => { a[dest + 1 + i] = v; });
          a[dest] = tmp[c2];
          return;
        }
      }
      if ((count1 | count2) >= minGallop) break;
    }
    do {
      count1 = len1 - gallopLeft(tmp[c2], a, base1, len1, len1 - 1);
      if (count1 > 0) {
        dest -= count1;
        c1 -= count1;
        a.slice(c1 + 1, c1 + 1 + count1).forEach((v, i) => { a[dest + 1 + i] = v; });
        len1 -= count1;
        if (len1 === 0) {
          state.minGallop = minGallop < 1 ? 1 : minGallop;
          while (len2-- > 0) a[dest--] = tmp[c2--];
          return;
        }
      }
      a[dest--] = tmp[c2--];
      len2--;
      if (len2 === 1) {
        state.minGallop = minGallop < 1 ? 1 : minGallop;
        dest -= len1;
        c1 -= len1;
        a.slice(c1 + 1, c1 + 1 + len1).forEach((v, i) => { a[dest + 1 + i] = v; });
        a[dest] = tmp[c2];
        return;
      }
      count2 = len2 - gallopRight(a[c1], tmp, 0, len2, len2 - 1);
      if (count2 > 0) {
        dest -= count2;
        c2 -= count2;
        for (let i = 0; i < count2; i++) a[dest + 1 + i] = tmp[c2 + 1 + i];
        len2 -= count2;
        if (len2 === 1) {
          state.minGallop = minGallop < 1 ? 1 : minGallop;
          dest -= len1;
          c1 -= len1;
          a.slice(c1 + 1, c1 + 1 + len1).forEach((v, i) => { a[dest + 1 + i] = v; });
          a[dest] = tmp[c2];
          return;
        }
        if (len2 === 0) {
          state.minGallop = minGallop < 1 ? 1 : minGallop;
          return;
        }
      }
      a[dest--] = a[c1--];
      len1--;
      if (len1 === 0) {
        state.minGallop = minGallop < 1 ? 1 : minGallop;
        while (len2-- > 0) a[dest--] = tmp[c2--];
        return;
      }
      minGallop--;
    } while (count1 >= MIN_GALLOP || count2 >= MIN_GALLOP);
    if (minGallop < 0) minGallop = 0;
    minGallop += 2;
  }
}

function mergeAt(state: SortState, i: number): void {
  const stack = state.stack;
  const base1 = stack[i].start;
  let len1 = stack[i].len;
  const base2 = stack[i + 1].start;
  let len2 = stack[i + 1].len;
  stack[i].len = len1 + len2;
  if (i === stack.length - 3) {
    stack[i + 1] = stack[i + 2];
  }
  stack.pop();
  // Trim already-ordered heads/tails like CPython merge_at.
  const k = gallopLeft(state.a[base2], state.a, base1, len1, 0);
  const trimmedBase1 = base1 + k;
  len1 -= k;
  if (len1 === 0) return;
  len2 = gallopRight(
    state.a[trimmedBase1 + len1 - 1],
    state.a,
    base2,
    len2,
    len2 - 1,
  );
  if (len2 === 0) return;
  if (len1 <= len2) mergeLo(state, trimmedBase1, len1, base2, len2);
  else mergeHi(state, trimmedBase1, len1, base2, len2);
}

function mergeCollapse(state: SortState): void {
  const stack = state.stack;
  while (stack.length > 1) {
    let n = stack.length - 2;
    if (n > 0 && stack[n - 1].len <= stack[n].len + stack[n + 1].len) {
      if (stack[n - 1].len < stack[n + 1].len) n--;
      mergeAt(state, n);
    } else if (stack[n].len <= stack[n + 1].len) {
      mergeAt(state, n);
    } else {
      break;
    }
  }
}

function mergeForceCollapse(state: SortState): void {
  const stack = state.stack;
  while (stack.length > 1) {
    let n = stack.length - 2;
    if (n > 0 && stack[n - 1].len < stack[n + 1].len) n--;
    mergeAt(state, n);
  }
}

function pythonSortedEntries(input: Entry[]): Entry[] {
  const a = [...input];
  const n = a.length;
  if (n < 2) return a;
  let minRun = n;
  let r = 0;
  while (minRun >= 64) {
    r |= minRun & 1;
    minRun >>= 1;
  }
  minRun += r;
  const state: SortState = { a, minGallop: MIN_GALLOP, stack: [] };
  let lo = 0;
  let remaining = n;
  while (remaining > 0) {
    // Count the next run; descending runs are reversed in place.
    let runLen: number;
    if (lo + 1 === n) {
      runLen = 1;
    } else if (tsLess(a[lo + 1], a[lo])) {
      let end = lo + 2;
      while (end < n && tsLess(a[end], a[end - 1])) end++;
      runLen = end - lo;
      let left = lo;
      let right = end - 1;
      while (left < right) {
        const tmp = a[left];
        a[left] = a[right];
        a[right] = tmp;
        left++;
        right--;
      }
    } else {
      let end = lo + 2;
      while (end < n && !(tsLess(a[end], a[end - 1]))) end++;
      runLen = end - lo;
    }
    if (runLen < minRun) {
      const force = Math.min(remaining, minRun);
      // Binary insertion sort a[lo:lo+force], first runLen sorted.
      for (let start = lo + runLen; start < lo + force; start++) {
        const pivot = a[start];
        let left = lo;
        let right = start;
        while (left < right) {
          const mid = (left + right) >> 1;
          if (tsLess(pivot, a[mid])) right = mid;
          else left = mid + 1;
        }
        for (let i = start; i > left; i--) a[i] = a[i - 1];
        a[left] = pivot;
      }
      runLen = force;
    }
    state.stack.push({ start: lo, len: runLen });
    mergeCollapse(state);
    lo += runLen;
    remaining -= runLen;
  }
  mergeForceCollapse(state);
  return a;
}

function applyVerdict(params: Obj): Record<string, unknown> {
  const rawEntries = Array.isArray(params.entries) ? params.entries : [];
  const entries: Entry[] = rawEntries.map((raw, index) => {
    const item = asObj(raw);
    const fact = asObj(item.timestamp);
    // Ranked kinds carry {kind, rank}; numeric kinds carry
    // the numeric fact shape; none/other carry {kind}.
    const kind = typeof fact.kind === "string" ? fact.kind : "num";
    const ts = kind === "num"
      ? numFact(item.timestamp).value
      : typeof fact.rank === "number"
        ? fact.rank
        : 0;
    return {
      index,
      status: enumText(item.status),
      backupType: enumText(item.backup_type),
      tsKind: kind,
      ts,
    };
  });
  const completed = entries.filter(
    (entry) => entry.status === "completed" || entry.status === "verified",
  );
  // Python sorted the completed list by timestamp before
  // any policy check; incompatible timestamp kinds refuse
  // at the comparison that reaches them, like the
  // TypeError in the deleted Python sort.
  const sorted = pythonSortedEntries(completed);
  const policy = enumText(params.policy_type);
  const remove = new Set<number>();
  if (policy === "count_based" || policy === "both") {
    const cap = numFact(params.max_backups);
    if (cap.other) {
      return fail("invalid_fact", "max_backups fact is malformed");
    }
    if (sorted.length > cap.value) {
      // Python sliced completed[:len - cap]: a float cap
      // (even integral) raised TypeError there.
      if (!cap.integer) {
        return fail("invalid_fact", "max_backups fact is malformed");
      }
      const excess = Math.min(sorted.length, sorted.length - cap.value);
      for (let i = 0; i < excess; i++) remove.add(sorted[i].index);
    }
  }
  if (policy === "time_based" || policy === "both") {
    const age = numFact(params.max_age_days);
    const now = numFact(params.now);
    if (age.other || now.other) {
      return fail("invalid_fact", "retention time fact is malformed");
    }
    const cutoff = now.value - age.value * 86400;
    for (const entry of sorted) {
      if (entry.tsKind !== "num") {
        return fail("invalid_fact", "timestamp fact is malformed");
      }
      if (entry.ts < cutoff) remove.add(entry.index);
    }
  }
  if (params.always_keep_full === true) {
    const full = sorted.filter((entry) => entry.backupType === "full");
    if (full.length > 0) {
      // Python max() by timestamp: first maximum wins ties.
      let newest = full[0];
      for (let i = 1; i < full.length; i++) {
        if (tsLess(newest, full[i])) newest = full[i];
      }
      remove.delete(newest.index);
    }
  }
  const removeIndices = [...remove].sort((a, b) => a - b);
  return { remove_indices: removeIndices, remove_count: removeIndices.length };
}

export interface BackupRetentionRequest {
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

export function dispatchBackupRetention(
  request: BackupRetentionRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.backup_retention_space_id);
  switch (request.method) {
    case "apply":
      return applyVerdict(params);
    default:
      return fail(
        "unknown_method",
        `unknown backup retention method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as BackupRetentionRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchBackupRetention(request),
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
