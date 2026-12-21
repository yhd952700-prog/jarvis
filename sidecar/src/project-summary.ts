// Project summary judgement core: the project
// summary judgement of the projects face (goal
// task counts with completed_unattributed counted
// completed, artifact filtering, output dedupe in
// first-appearance order with artifact-owner over
// goal-owner over default choice, last-activity
// max over project/goal stamps with Python float()
// coercion and bad stamps skipped, 20-output
// preview truncation, list sort by last activity
// descending, stable) as a deterministic plan.
// This core stores nothing and reads nothing --
// Python keeps the project/goal stores as single
// truth and passes typed facts only: task status
// strings, artifact shape/dedupe-key/owner-presence
// facts, stamp facts. Project names, goal titles,
// artifact paths and account ids never cross IPC;
// Python refills them locally by index/choice.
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
// in src/gateway/projects.py): the rules are
// JARVIS's own judgement, moved here verbatim so
// project summary selection has ONE authority; the
// Python copy is deleted. Artifact path
// canonicalisation (backslash/whitespace/slash
// stripping) stays Python extraction, like the
// meeting-link regexes: only its dedupe key and
// shape facts cross. Malformed stored shapes raise
// the same Python error types the old judgement
// raised. Sidecar unavailable fails closed in
// Python: no project summary is fabricated.
//
// Space guard layer + JSON dispatch are the JARVIS
// seam: projects are read under the account gate
// the gateway owns and travel under the
// global_legacy envelope; a payload claiming a
// Space must claim the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class ProjectSummaryCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;

  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "ProjectSummaryCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new ProjectSummaryCoreError(reason, message, params);
}

function pyFail(errorType: string, message: string): never {
  // error type rides in the reason: the sidecar RPC
  // envelope carries name[reason]: message only.
  return fail(`python_error:${errorType}`, message, {
    error_type: errorType,
  });
}

type Obj = Record<string, unknown>;

function asObj(value: unknown): Obj {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? (value as Obj)
    : {};
}

function asArr(value: unknown): unknown[] {
  return Array.isArray(value) ? value : [];
}

// --- Python float() coercion of a stamp fact ---
// Returns null when the old judgement skipped the
// stamp (None / TypeError / ValueError).
const ND_BLOCKS: Array<[number, number]> = [
  [0x30, 0x39], [0x660, 0x669], [0x6f0, 0x6f9], [0x7c0, 0x7c9],
  [0x966, 0x96f], [0x9e6, 0x9ef], [0xa66, 0xa6f], [0xae6, 0xaef],
  [0xb66, 0xb6f], [0xbe6, 0xbef], [0xc66, 0xc6f], [0xce6, 0xcef],
  [0xd66, 0xd6f], [0xde6, 0xdef], [0xe50, 0xe59], [0xed0, 0xed9],
  [0xf20, 0xf29], [0x1040, 0x1049], [0x1090, 0x1099],
  [0x17e0, 0x17e9], [0x1810, 0x1819], [0x1946, 0x194f],
  [0x19d0, 0x19d9], [0x1a80, 0x1a89], [0x1a90, 0x1a99],
  [0x1b50, 0x1b59], [0x1bb0, 0x1bb9], [0x1c40, 0x1c49],
  [0x1c50, 0x1c59], [0xa620, 0xa629], [0xa8d0, 0xa8d9],
  [0xa900, 0xa909], [0xa9d0, 0xa9d9], [0xa9f0, 0xa9f9],
  [0xaa50, 0xaa59], [0xabf0, 0xabf9], [0xff10, 0xff19],
];

function ndDigit(ch: string): string | null {
  const cp = ch.codePointAt(0) as number;
  for (const [lo, hi] of ND_BLOCKS) {
    if (cp >= lo && cp <= hi) return String(cp - lo);
  }
  return null;
}

function parsePyFloatString(raw: string): number | null {
  let text = "";
  for (const ch of raw) text += ndDigit(ch) ?? ch;
  const trimmed = text.trim();
  const match =
    /^([+-]?)(inf(inity)?|nan)$/i.exec(trimmed);
  if (match) {
    if (/nan/i.test(match[2])) return NaN;
    return match[1] === "-" ? -Infinity : Infinity;
  }
  // CPython: underscores only between digits.
  const digit = "[0-9](?:_?[0-9])*";
  const re = new RegExp(
    `^[+-]?(?:${digit}(?:\\.(?:${digit})?)?|\\.${digit})` +
      `(?:[eE][+-]?${digit})?$`,
  );
  if (!re.test(trimmed)) return null;
  return Number(trimmed.replace(/_/g, ""));
}

function stampFloat(fact: Obj): number | null {
  switch (fact.kind) {
    case "none":
    case "other":
      return null;
    case "bool":
      return fact.value === true ? 1 : 0;
    case "int": {
      const value = Number(String(fact.value ?? "0"));
      if (!Number.isFinite(value)) {
        pyFail("OverflowError", "int too large to convert to float");
      }
      return value;
    }
    case "float": {
      if (fact.value === "inf") return Infinity;
      if (fact.value === "-inf") return -Infinity;
      if (fact.value === "nan") return NaN;
      return typeof fact.value === "number" ? fact.value : null;
    }
    case "str":
      return parsePyFloatString(String(fact.value ?? ""));
    default:
      return null;
  }
}

function encodeFloat(value: number): Record<string, unknown> {
  if (Number.isNaN(value)) return { kind: "float", value: "nan" };
  if (value === Infinity) return { kind: "float", value: "inf" };
  if (value === -Infinity) return { kind: "float", value: "-inf" };
  return { kind: "float", value };
}

// --- goal summary judgement (old _goals_for_project) ---
function judgeGoal(goal: Obj): Record<string, unknown> {
  const tasks = asObj(goal.tasks);
  const taskKind = String(tasks.kind ?? "missing");
  let completed = 0;
  let failed = 0;
  let taskCount = 0;
  if (taskKind === "other") {
    pyFail(
      "TypeError",
      `'${String(tasks.type_name ?? "object")}' object is not iterable`,
    );
  } else if (taskKind !== "missing" && taskKind !== "falsy") {
    const entries = asArr(tasks.entries);
    taskCount =
      typeof tasks.count === "number" ? tasks.count : entries.length;
    for (const raw of entries) {
      const entry = asObj(raw);
      if (entry.is_dict !== true) {
        pyFail(
          "AttributeError",
          `'${String(entry.type_name ?? "object")}' object has no ` +
            `attribute 'get'`,
        );
      }
      if (
        entry.status === "completed" ||
        entry.status === "completed_unattributed"
      ) {
        completed += 1;
      }
    }
    for (const raw of entries) {
      if (asObj(raw).status === "failed") failed += 1;
    }
  }
  if (goal.has_goal_id !== true) {
    pyFail("KeyError", "'goal_id'");
  }
  if (goal.has_state !== true) {
    pyFail("KeyError", "'state'");
  }
  const artifacts = asObj(goal.artifacts);
  const artifactKind = String(artifacts.kind ?? "falsy");
  const artifactIndices: number[] = [];
  if (artifactKind === "other") {
    pyFail(
      "TypeError",
      `'${String(artifacts.type_name ?? "object")}' object is not iterable`,
    );
  } else if (artifactKind !== "falsy") {
    const entries = asArr(artifacts.entries);
    for (let i = 0; i < entries.length; i += 1) {
      const entry = asObj(entries[i]);
      if (entry.is_str === true && entry.strip_nonempty === true) {
        artifactIndices.push(i);
      }
    }
  }
  return {
    task_count: taskCount,
    completed_tasks: completed,
    failed_tasks: failed,
    artifact_indices: artifactIndices,
    owners_is_dict: goal.owners_is_dict === true,
  };
}

const OUTPUT_PREVIEW_LIMIT = 20;

function judgeProject(project: Obj): Record<string, unknown> {
  const goals = asArr(project.goals).map(asObj);
  const goalSummaries = goals.map(judgeGoal);

  // Outputs: dedupe by canonical-path key in
  // first-appearance order; owner choice artifact
  // owner (truthy and stripped non-empty) over
  // explicit goal owner over local default.
  const seen = new Set<string>();
  const outputs: Record<string, unknown>[] = [];
  for (let g = 0; g < goals.length; g += 1) {
    const entries = asArr(asObj(goals[g].artifacts).entries);
    for (const index of goalSummaries[g].artifact_indices as number[]) {
      const entry = asObj(entries[index]);
      if (entry.normalized_nonempty !== true) continue;
      const key = String(entry.dedupe_key ?? "");
      if (seen.has(key)) continue;
      seen.add(key);
      const owner =
        entry.owner_truthy === true &&
        entry.owner_stripped_nonempty === true
          ? "artifact"
          : goals[g].owner_explicit === true
            ? "goal"
            : "default";
      outputs.push({ goal: g, artifact: index, owner });
    }
  }

  // Last activity: max of coerced stamps in old
  // order (project updated/created, then each
  // goal updated/created); iterative max keeps
  // Python's NaN behaviour.
  const stamps: number[] = [];
  const collect = (fact: unknown) => {
    const value = stampFloat(asObj(fact));
    if (value !== null) stamps.push(value);
  };
  collect(project.updated);
  collect(project.created);
  for (const goal of goals) {
    collect(goal.updated);
    collect(goal.created);
  }
  let lastActivity: Record<string, unknown> = { kind: "none" };
  if (stamps.length > 0) {
    let best = stamps[0];
    for (const value of stamps.slice(1)) {
      if (value > best) best = value;
    }
    lastActivity = encodeFloat(best);
  }

  const preview = project.preview === true;
  return {
    goal_count: goals.length,
    last_activity: lastActivity,
    output_count: outputs.length,
    outputs: preview ? outputs.slice(0, OUTPUT_PREVIEW_LIMIT) : outputs,
    outputs_capped: preview
      ? outputs.length > OUTPUT_PREVIEW_LIMIT
      : false,
    goals: goalSummaries,
  };
}

// --- list sort: key = last_activity or created or 0,
// descending, stable (CPython reverse-sort form) ---
// Python value tree for sort keys: last_activity
// float, else the raw created_at (any stored shape),
// else 0. Comparisons/equality follow CPython.
type PyValue = {
  t: string;
  v?: unknown;
  typeName?: string;
};

function pyTypeName(value: PyValue): string {
  return value.t === "other"
    ? String(value.typeName ?? "object")
    : value.t === "none"
      ? "NoneType"
      : value.t;
}

function isNumeric(value: PyValue): boolean {
  return value.t === "bool" || value.t === "int" || value.t === "float";
}

function numericBig(value: PyValue): bigint | null {
  if (value.t === "bool") return value.v === true ? 1n : 0n;
  if (value.t === "int") return BigInt(String(value.v ?? "0"));
  return null;
}

function numericFloat(value: PyValue): number {
  if (value.t === "float") {
    if (value.v === "inf") return Infinity;
    if (value.v === "-inf") return -Infinity;
    if (value.v === "nan") return NaN;
    return value.v as number;
  }
  return Number(numericBig(value));
}

function pyEqual(a: PyValue, b: PyValue): boolean {
  if (isNumeric(a) && isNumeric(b)) {
    const ab = numericBig(a);
    const bb = numericBig(b);
    if (ab !== null && bb !== null) return ab === bb;
    return numericFloat(a) === numericFloat(b);
  }
  if (a.t !== b.t) {
    // set == frozenset compares by elements in Python.
    const setLike = (x: PyValue) =>
      x.t === "set" || x.t === "frozenset";
    if (setLike(a) && setLike(b)) return setEqual(a, b);
    return false;
  }
  switch (a.t) {
    case "none":
      return true;
    case "str":
      return a.v === b.v;
    case "list":
    case "tuple": {
      const av = a.v as PyValue[];
      const bv = b.v as PyValue[];
      return (
        av.length === bv.length &&
        av.every((item, i) => pyEqual(item, bv[i]))
      );
    }
    case "dict": {
      const av = a.v as Array<[PyValue, PyValue]>;
      const bv = b.v as Array<[PyValue, PyValue]>;
      if (av.length !== bv.length) return false;
      return av.every(([ak, avalue]) => {
        const hit = bv.find(([bk]) => pyEqual(ak, bk));
        return hit !== undefined && pyEqual(avalue, hit[1]);
      });
    }
    case "set":
    case "frozenset":
      return setEqual(a, b);
    default:
      return false;
  }
}

function setEqual(a: PyValue, b: PyValue): boolean {
  const av = a.v as PyValue[];
  const bv = b.v as PyValue[];
  return (
    av.length === bv.length &&
    av.every((item) => bv.some((other) => pyEqual(item, other)))
  );
}

function pyLess(a: PyValue, b: PyValue): boolean {
  if (isNumeric(a) && isNumeric(b)) {
    const ab = numericBig(a);
    const bb = numericBig(b);
    if (ab !== null && bb !== null) return ab < bb;
    const af = numericFloat(a);
    const bf = numericFloat(b);
    if (ab !== null && Number.isFinite(bf)) {
      if (bf === Math.trunc(bf)) return ab < BigInt(bf);
      return ab <= BigInt(Math.floor(bf));
    }
    if (bb !== null && Number.isFinite(af)) {
      if (af === Math.trunc(af)) return BigInt(af) < bb;
      return BigInt(Math.floor(af)) < bb;
    }
    return af < bf;
  }
  if (a.t === "str" && b.t === "str") {
    const ai = [...(a.v as string)];
    const bi = [...(b.v as string)];
    for (let i = 0; i < Math.min(ai.length, bi.length); i += 1) {
      const ac = ai[i].codePointAt(0) as number;
      const bc = bi[i].codePointAt(0) as number;
      if (ac !== bc) return ac < bc;
    }
    return ai.length < bi.length;
  }
  if (
    (a.t === "list" && b.t === "list") ||
    (a.t === "tuple" && b.t === "tuple")
  ) {
    const av = a.v as PyValue[];
    const bv = b.v as PyValue[];
    for (let i = 0; i < Math.min(av.length, bv.length); i += 1) {
      if (!pyEqual(av[i], bv[i])) return pyLess(av[i], bv[i]);
    }
    return av.length < bv.length;
  }
  const setLike = (x: PyValue) => x.t === "set" || x.t === "frozenset";
  if (setLike(a) && setLike(b)) {
    const av = a.v as PyValue[];
    const bv = b.v as PyValue[];
    return (
      av.length < bv.length &&
      av.every((item) => bv.some((other) => pyEqual(item, other)))
    );
  }
  return pyFail(
    "TypeError",
    `'<' not supported between instances of '${pyTypeName(a)}' and ` +
      `'${pyTypeName(b)}'`,
  );
}

function sortKeyOf(
  entry: Record<string, unknown>,
  project: Obj,
): PyValue {
  const last = asObj(entry.last_activity);
  if (last.kind === "float") {
    const value =
      last.value === "inf"
        ? Infinity
        : last.value === "-inf"
          ? -Infinity
          : last.value === "nan"
            ? NaN
            : (last.value as number);
    // Python truthiness: NaN is truthy, only 0.0 falls through.
    if (value !== 0) return { t: "float", v: last.value };
  }
  const created = asObj(project.created);
  if (created.truthy === true) {
    switch (created.kind) {
      case "bool":
        return { t: "bool", v: created.value === true };
      case "int":
        return { t: "int", v: String(created.value ?? "0") };
      case "float":
        return { t: "float", v: created.value };
      case "str":
        return { t: "str", v: String(created.value ?? "") };
      default: {
        const encoded = asObj(created.value);
        if (typeof encoded.t === "string") {
          return {
            t: encoded.t,
            v: encoded.v,
            typeName: encoded.type_name as string | undefined,
          };
        }
        return {
          t: "other",
          typeName: String(created.type_name ?? "object"),
        };
      }
    }
  }
  return { t: "int", v: "0" };
}

function sortOrder(
  entries: Record<string, unknown>[],
  projects: Obj[],
): number[] {
  const keys = entries.map((entry, i) => sortKeyOf(entry, projects[i]));
  const less = (a: number, b: number) => pyLess(keys[a], keys[b]);
  // CPython list.sort(reverse=True): reverse, stable
  // ascending timsort, reverse back. Run detection,
  // binary-sort extension and galloping merges are
  // reproduced so NaN keys (every comparison false,
  // so a NaN extends an ascending run) and mixed-type
  // TypeErrors land exactly where CPython lands them.
  const a = entries.map((_, i) => i).reverse();
  const n = a.length;
  if (n < 2) return a.reverse();

  const reverseRange = (lo: number, hi: number) => {
    let i = lo;
    let j = hi - 1;
    while (i < j) {
      [a[i], a[j]] = [a[j], a[i]];
      i += 1;
      j -= 1;
    }
  };

  const countRun = (lo: number, hi: number): number => {
    if (hi - lo < 2) return hi - lo;
    let k = lo + 2;
    if (less(a[lo + 1], a[lo])) {
      while (k < hi && less(a[k], a[k - 1])) k += 1;
      reverseRange(lo, k);
    } else {
      while (k < hi && !less(a[k], a[k - 1])) k += 1;
    }
    return k - lo;
  };

  const binarySort = (lo: number, hi: number, start: number) => {
    for (let s = start; s < hi; s += 1) {
      const pivot = a[s];
      let l = lo;
      let h = s;
      while (l < h) {
        const mid = (l + h) >> 1;
        if (less(pivot, a[mid])) h = mid;
        else l = mid + 1;
      }
      a.splice(s, 1);
      a.splice(l, 0, pivot);
    }
  };

  // First index in arr[base..base+len) with key < arr[i]
  // false at/after it (gallop_right), hinted.
  const gallopRight = (
    key: number, arr: number[], base: number, len: number,
    hint: number,
  ): number => {
    let lastOfs = 0;
    let ofs = 1;
    if (less(key, arr[base + hint])) {
      const maxOfs = hint + 1;
      while (ofs < maxOfs && less(key, arr[base + hint - ofs])) {
        lastOfs = ofs;
        ofs = (ofs << 1) + 1;
        if (ofs <= 0) ofs = maxOfs;
      }
      if (ofs > maxOfs) ofs = maxOfs;
      lastOfs = hint - ofs;
      ofs = hint - lastOfs;
      // binary search in (lastOfs, hint]
      let l = lastOfs + 1;
      let h = hint + 1;
      while (l < h) {
        const mid = (l + h) >> 1;
        if (less(key, arr[base + mid])) h = mid;
        else l = mid + 1;
      }
      return l;
    }
    const maxOfs = len - hint;
    while (ofs < maxOfs && !less(key, arr[base + hint + ofs])) {
      lastOfs = ofs;
      ofs = (ofs << 1) + 1;
      if (ofs <= 0) ofs = maxOfs;
    }
    if (ofs > maxOfs) ofs = maxOfs;
    lastOfs += hint;
    ofs += hint;
    let l = lastOfs + 1;
    let h = ofs;
    while (l < h) {
      const mid = (l + h) >> 1;
      if (less(key, arr[base + mid])) h = mid;
      else l = mid + 1;
    }
    return l;
  };

  // First index with arr[i] < key false at/after it
  // (gallop_left), hinted.
  const gallopLeft = (
    key: number, arr: number[], base: number, len: number,
    hint: number,
  ): number => {
    let lastOfs = 0;
    let ofs = 1;
    if (less(arr[base + hint], key)) {
      const maxOfs = len - hint;
      while (ofs < maxOfs && less(arr[base + hint + ofs], key)) {
        lastOfs = ofs;
        ofs = (ofs << 1) + 1;
        if (ofs <= 0) ofs = maxOfs;
      }
      if (ofs > maxOfs) ofs = maxOfs;
      lastOfs += hint;
      ofs += hint;
      let l = lastOfs + 1;
      let h = ofs;
      while (l < h) {
        const mid = (l + h) >> 1;
        if (less(arr[base + mid], key)) l = mid + 1;
        else h = mid;
      }
      return l;
    }
    const maxOfs = hint + 1;
    while (ofs < maxOfs && !less(arr[base + hint - ofs], key)) {
      lastOfs = ofs;
      ofs = (ofs << 1) + 1;
      if (ofs <= 0) ofs = maxOfs;
    }
    if (ofs > maxOfs) ofs = maxOfs;
    lastOfs = hint - ofs;
    ofs = hint - lastOfs;
    let l = lastOfs + 1;
    let h = hint + 1;
    while (l < h) {
      const mid = (l + h) >> 1;
      if (less(arr[base + mid], key)) l = mid + 1;
      else h = mid;
    }
    return l;
  };

  let minGallop = 7;

  const mergeLo = (
    base1: number, len1: number, base2: number, len2: number,
  ) => {
    const tmp = a.slice(base1, base1 + len1);
    let i = 0;
    let j = base2;
    let dest = base1;
    a[dest] = a[j];
    dest += 1;
    j += 1;
    len2 -= 1;
    if (len2 === 0) {
      while (i < len1) { a[dest] = tmp[i]; dest += 1; i += 1; }
      return;
    }
    if (len1 === 1) {
      while (len2 > 0) { a[dest] = a[j]; dest += 1; j += 1; len2 -= 1; }
      a[dest] = tmp[i];
      return;
    }
    for (;;) {
      let count1 = 0;
      let count2 = 0;
      for (;;) {
        if (less(a[j], tmp[i])) {
          a[dest] = a[j]; dest += 1; j += 1; count2 += 1; count1 = 0;
          len2 -= 1;
          if (len2 === 0) {
            while (i < len1) { a[dest] = tmp[i]; dest += 1; i += 1; }
            return;
          }
        } else {
          a[dest] = tmp[i]; dest += 1; i += 1; count1 += 1; count2 = 0;
          len1 -= 1;
          if (len1 === 1) {
            while (len2 > 0) {
              a[dest] = a[j]; dest += 1; j += 1; len2 -= 1;
            }
            a[dest] = tmp[i];
            return;
          }
        }
        if (count1 >= minGallop || count2 >= minGallop) break;
      }
      for (;;) {
        const k1 = gallopRight(a[j], tmp, i, len1, 0);
        for (let k = 0; k < k1; k += 1) {
          a[dest] = tmp[i]; dest += 1; i += 1;
        }
        len1 -= k1;
        if (len1 <= 1) {
          if (len1 === 1) {
            while (len2 > 0) {
              a[dest] = a[j]; dest += 1; j += 1; len2 -= 1;
            }
            a[dest] = tmp[i];
          } else {
            while (len2 > 0) {
              a[dest] = a[j]; dest += 1; j += 1; len2 -= 1;
            }
          }
          return;
        }
        a[dest] = a[j]; dest += 1; j += 1; len2 -= 1;
        if (len2 === 0) {
          while (i < tmp.length) {
            a[dest] = tmp[i]; dest += 1; i += 1;
          }
          return;
        }
        const k2 = gallopLeft(tmp[i], a, j, len2, 0);
        for (let k = 0; k < k2; k += 1) {
          a[dest] = a[j]; dest += 1; j += 1;
        }
        len2 -= k2;
        if (len2 === 0) {
          while (i < tmp.length) {
            a[dest] = tmp[i]; dest += 1; i += 1;
          }
          return;
        }
        if (len2 === 1) {
          // copy remaining tmp, then last right element
          // handled by outer invariants below
        }
        a[dest] = tmp[i]; dest += 1; i += 1; len1 -= 1;
        if (len1 === 1) {
          while (len2 > 0) {
            a[dest] = a[j]; dest += 1; j += 1; len2 -= 1;
          }
          a[dest] = tmp[i];
          return;
        }
        minGallop -= 1;
        if (k1 < 7 && k2 < 7) break;
      }
      if (minGallop < 0) minGallop = 0;
      minGallop += 2;
    }
  };

  const mergeHi = (
    base1: number, len1: number, base2: number, len2: number,
  ) => {
    const tmp = a.slice(base2, base2 + len2);
    let i = base1 + len1 - 1;
    let j = len2 - 1;
    let dest = base2 + len2 - 1;
    a[dest] = a[i];
    dest -= 1;
    i -= 1;
    len1 -= 1;
    if (len1 === 0) {
      while (j >= 0) { a[dest] = tmp[j]; dest -= 1; j -= 1; }
      return;
    }
    if (len2 === 1) {
      while (len1 > 0) { a[dest] = a[i]; dest -= 1; i -= 1; len1 -= 1; }
      a[dest] = tmp[j];
      return;
    }
    for (;;) {
      let count1 = 0;
      let count2 = 0;
      for (;;) {
        if (less(tmp[j], a[i])) {
          a[dest] = a[i]; dest -= 1; i -= 1; count1 += 1; count2 = 0;
          len1 -= 1;
          if (len1 === 0) {
            while (j >= 0) { a[dest] = tmp[j]; dest -= 1; j -= 1; }
            return;
          }
        } else {
          a[dest] = tmp[j]; dest -= 1; j -= 1; count2 += 1; count1 = 0;
          len2 -= 1;
          if (len2 === 1) {
            while (len1 > 0) {
              a[dest] = a[i]; dest -= 1; i -= 1; len1 -= 1;
            }
            a[dest] = tmp[j];
            return;
          }
        }
        if (count1 >= minGallop || count2 >= minGallop) break;
      }
      for (;;) {
        let k1 = gallopRight(tmp[j], a, base1, len1, len1 - 1);
        k1 = len1 - k1;
        for (let k = 0; k < k1; k += 1) {
          a[dest] = a[i]; dest -= 1; i -= 1;
        }
        len1 -= k1;
        if (len1 === 0) {
          while (j >= 0) { a[dest] = tmp[j]; dest -= 1; j -= 1; }
          return;
        }
        a[dest] = tmp[j]; dest -= 1; j -= 1; len2 -= 1;
        if (len2 === 1) {
          while (len1 > 0) {
            a[dest] = a[i]; dest -= 1; i -= 1; len1 -= 1;
          }
          a[dest] = tmp[j];
          return;
        }
        let k2 = gallopLeft(a[i], tmp, 0, len2, len2 - 1);
        k2 = len2 - k2;
        for (let k = 0; k < k2; k += 1) {
          a[dest] = tmp[j]; dest -= 1; j -= 1;
        }
        len2 -= k2;
        if (len2 <= 1) {
          if (len2 === 1) {
            while (len1 > 0) {
              a[dest] = a[i]; dest -= 1; i -= 1; len1 -= 1;
            }
            a[dest] = tmp[j];
          } else {
            while (len1 > 0) {
              a[dest] = a[i]; dest -= 1; i -= 1; len1 -= 1;
            }
          }
          return;
        }
        a[dest] = a[i]; dest -= 1; i -= 1; len1 -= 1;
        if (len1 === 0) {
          while (j >= 0) { a[dest] = tmp[j]; dest -= 1; j -= 1; }
          return;
        }
        minGallop -= 1;
        if (k1 < 7 && k2 < 7) break;
      }
      if (minGallop < 0) minGallop = 0;
      minGallop += 2;
    }
  };

  const runs: Array<{ base: number; len: number }> = [];

  const mergeAt = (idx: number) => {
    let base1 = runs[idx].base;
    let len1 = runs[idx].len;
    const base2 = runs[idx + 1].base;
    let len2 = runs[idx + 1].len;
    runs[idx].len = len1 + len2;
    runs.splice(idx + 1, 1);
    const k = gallopRight(a[base2], a, base1, len1, 0);
    base1 += k;
    len1 -= k;
    if (len1 === 0) return;
    len2 = gallopLeft(a[base1 + len1 - 1], a, base2, len2, len2 - 1);
    if (len2 === 0) return;
    if (len1 <= len2) mergeLo(base1, len1, base2, len2);
    else mergeHi(base1, len1, base2, len2);
  };

  const mergeCollapse = () => {
    while (runs.length > 1) {
      let idx = runs.length - 2;
      if (
        idx > 0 &&
        runs[idx - 1].len <= runs[idx].len + runs[idx + 1].len
      ) {
        if (runs[idx - 1].len < runs[idx + 1].len) idx -= 1;
        mergeAt(idx);
      } else if (runs[idx].len <= runs[idx + 1].len) {
        mergeAt(idx);
      } else {
        break;
      }
    }
  };

  let minRun = n;
  {
    let r = 0;
    let m = n;
    while (m >= 32) {
      r |= m & 1;
      m >>= 1;
    }
    minRun = m + r;
  }
  let lo = 0;
  let remaining = n;
  while (remaining > 0) {
    let runLen = countRun(lo, n);
    if (runLen < minRun) {
      const force = Math.min(remaining, minRun);
      binarySort(lo, lo + force, lo + runLen);
      runLen = force;
    }
    runs.push({ base: lo, len: runLen });
    mergeCollapse();
    lo += runLen;
    remaining -= runLen;
  }
  while (runs.length > 1) mergeAt(runs.length - 2);
  return a.reverse();
}

function summarizePlan(params: Obj): Record<string, unknown> {
  const projects = asArr(params.projects).map(asObj);
  const entries = projects.map(judgeProject);
  const order =
    params.sort === true
      ? sortOrder(entries, projects)
      : entries.map((_, i) => i);
  return { entries, order };
}

export interface ProjectSummaryRequest {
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

export function dispatchProjectSummary(
  request: ProjectSummaryRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.project_summary_space_id);
  switch (request.method) {
    case "summarize":
      return summarizePlan(params);
    default:
      return fail(
        "unknown_method",
        `unknown project summary method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as ProjectSummaryRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchProjectSummary(request),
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
