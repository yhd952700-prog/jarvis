// Org CLI judgement core: the deterministic verdicts
// behind the OrgManager CLI surface
// (src/cli/org_commands.py) -- org tree root/child
// selection and recursion order with manager
// presence and member counts, team/member name
// ordering, member team/role/agent filtering,
// add/remove member gates, role hierarchy counts,
// capacity filtering/summation/averaging with
// Python round(x, 2) semantics, and performance
// scope selection. This core stores nothing and
// reads nothing -- Python keeps team/member names,
// emails and descriptions and passes typed facts
// only (id equality codes, name lexicographic
// ranks, role equality probes, truthiness /
// lookup / length probe outcomes, capacity numeric
// facts); original text never crosses IPC and is
// refilled locally. Org CLI is a cold path (one
// user-triggered `python -m src.cli org ...` run
// over in-memory demo data, not the RBAC/approval
// surface); a core outage fails closed and no org
// verdict is fabricated.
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
// compliance/DUAL-ENGINE-SBOM.json. Upstream source
// was not checked out or copied.
//
// JARVIS adaptations, registered not hidden
// (carried over from the deleted Python judgement
// in src/cli/org_commands.py OrgManager): the rules
// are JARVIS's own judgement, moved here verbatim
// so org CLI has ONE authority; the Python copy is
// deleted. Quirks preserved: tree children are
// built before the node's own manager/member-count
// is read, a team whose team_id field points at
// another registry entry renders that entry, root
// label falls back to "top", capacity averages are
// int 0 when empty, by-team averages key off
// member_ids truthiness, performance metrics stay
// null (scope selection only).
// Narrowing registered: argparse registration /
// dispatch, demo seed data, Team/Member dataclasses
// and in-memory storage, uuid/timestamp generation
// stay Python data plane; only tree/filter/sort/
// gate/count/aggregation judgement moved.
//
// Space guard layer + JSON dispatch are the JARVIS
// seam: org CLI judgement is owner-global at this
// seam and travels under the global_legacy
// envelope; a payload claiming a Space must claim
// the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class OrgCliCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;

  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "OrgCliCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new OrgCliCoreError(reason, message, params);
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

function intOr(value: unknown, fallback = -1): number {
  return typeof value === "number" && Number.isInteger(value)
    ? value
    : fallback;
}

function errOr(value: unknown): string | null {
  return typeof value === "string" && value ? value : null;
}

// --- Python numeric semantics --------------------------------------
// Fact: {kind:"int"|"bool", value:"<decimal>"} |
// {kind:"float", value:"<python repr>"} | {kind:"bad"}.
type Num =
  | { kind: "int"; v: bigint }
  | { kind: "float"; v: number }
  | { kind: "bad"; v: 0 };

const BAD: Num = { kind: "bad", v: 0 };
const INT_ZERO: Num = { kind: "int", v: 0n };

function parseNum(fact: Obj): Num {
  const value = typeof fact.value === "string" ? fact.value : "";
  if (fact.kind === "int" || fact.kind === "bool") {
    try {
      return { kind: "int", v: BigInt(value) };
    } catch {
      return BAD;
    }
  }
  if (fact.kind === "float") {
    if (value === "inf") return { kind: "float", v: Infinity };
    if (value === "-inf") return { kind: "float", v: -Infinity };
    if (value === "nan") return { kind: "float", v: NaN };
    const parsed = Number(value);
    return Number.isNaN(parsed) && value !== "nan" ? BAD : { kind: "float", v: parsed };
  }
  return BAD;
}

type Arith = { num: Num; error: string | null };

function intToFloat(v: bigint): Arith {
  const converted = Number(v);
  if (!Number.isFinite(converted)) {
    return { num: BAD, error: "overflow" };
  }
  return { num: { kind: "float", v: converted }, error: null };
}

function add(a: Num, b: Num): Arith {
  if (a.kind === "bad" || b.kind === "bad") return { num: BAD, error: "type" };
  if (a.kind === "int" && b.kind === "int") {
    return { num: { kind: "int", v: a.v + b.v }, error: null };
  }
  const fa = a.kind === "float" ? { num: a, error: null } : intToFloat(a.v);
  if (fa.error) return fa;
  const fb = b.kind === "float" ? { num: b, error: null } : intToFloat(b.v);
  if (fb.error) return fb;
  return {
    num: { kind: "float", v: (fa.num as { v: number }).v + (fb.num as { v: number }).v },
    error: null,
  };
}



// Python int true division: correctly rounded quotient,
// OverflowError when the quotient exceeds float range.
function intTrueDivide(a: bigint, b: bigint): Arith {
  if (a === 0n) return { num: { kind: "float", v: 0 }, error: null };
  const negative = (a < 0n) !== (b < 0n);
  const num = a < 0n ? -a : a;
  const den = b < 0n ? -b : b;
  const e = num.toString(2).length - den.toString(2).length;
  const s = 53 - e;
  let q: bigint;
  let rem: bigint;
  let scaledDen: bigint;
  if (s >= 0) {
    const scaled = num << BigInt(s);
    q = scaled / den;
    rem = scaled % den;
    scaledDen = den;
  } else {
    scaledDen = den << BigInt(-s);
    q = num / scaledDen;
    rem = num % scaledDen;
  }
  let exponent = e - 53;
  if (q >= (1n << 53n)) {
    const dropped = q & 1n;
    q >>= 1n;
    exponent += 1;
    if (dropped === 1n && (rem > 0n || q % 2n === 1n)) q += 1n;
  } else {
    const twice = rem * 2n;
    if (twice > scaledDen || (twice === scaledDen && q % 2n === 1n)) {
      q += 1n;
    }
  }
  const value = Number(q) * 2 ** exponent;
  if (!Number.isFinite(value)) return { num: BAD, error: "overflow" };
  return { num: { kind: "float", v: negative ? -value : value }, error: null };
}

// Python sum() semantics (CPython 3.12 phases):
// int/bool items accumulate in a C long; the first
// float plain-adds to that int state and starts the
// float phase; later floats are Neumaier-compensated,
// later ints plain-add. Final f + c only when c is
// finite and nonzero. A big int drops to the generic
// left-fold path.
function sumNums(nums: Num[], boolFlags: boolean[] = []): Arith {
  const LONG_MIN = -(1n << 63n);
  const LONG_MAX = (1n << 63n) - 1n;
  let iResult = 0n;
  let fResult = 0;
  let compensation = 0;
  let floatSeen = false;
  for (let index = 0; index < nums.length; index += 1) {
    const num = nums[index];
    if (num.kind === "bad") return { num: BAD, error: "type" };
    const generic = (num.kind === "int"
        && (num.v < LONG_MIN || num.v > LONG_MAX
          || iResult + num.v < LONG_MIN
          || iResult + num.v > LONG_MAX));
    if (generic) {
      let total: Num = floatSeen
        ? {
          kind: "float",
          v: compensation !== 0 && Number.isFinite(compensation)
            ? fResult + compensation
            : fResult,
        }
        : { kind: "int", v: iResult };
      for (let rest = index; rest < nums.length; rest += 1) {
        const next = add(total, nums[rest]);
        if (next.error) return next;
        total = next.num;
      }
      return { num: total, error: null };
    }
    if (num.kind === "int") {
      if (floatSeen) {
        // Int items after a float plain-add into the
        // float accumulator; compensation is retained.
        fResult += Number(num.v);
      } else {
        iResult += num.v;
      }
    } else if (!floatSeen) {
      // Phase transition: first float plain-adds to
      // the accumulated int state, compensation zero.
      fResult = Number(iResult) + num.v;
      compensation = 0;
      iResult = 0n;
      floatSeen = true;
    } else {
      const x = num.v;
      const t = fResult + x;
      if (Math.abs(fResult) >= Math.abs(x)) {
        compensation += (fResult - t) + x;
      } else {
        compensation += (x - t) + fResult;
      }
      fResult = t;
    }
  }
  if (!floatSeen) return { num: { kind: "int", v: iResult }, error: null };
  return {
    num: {
      kind: "float",
      v: compensation !== 0 && Number.isFinite(compensation)
        ? fResult + compensation
        : fResult,
    },
    error: null,
  };
}

// Python round(x, 2): round-half-even on the exact
// binary value; int unchanged; non-finite unchanged.
function pyRound2(num: Num): Num {
  if (num.kind !== "float") return num;
  const x = num.v;
  if (!Number.isFinite(x) || x === 0) return num;
  const view = new DataView(new ArrayBuffer(8));
  view.setFloat64(0, x);
  const bits = view.getBigUint64(0);
  const negative = (bits >> 63n) === 1n;
  const expBits = Number((bits >> 52n) & 0x7ffn);
  const frac = bits & ((1n << 52n) - 1n);
  let mantissa: bigint;
  let exponent: number;
  if (expBits === 0) {
    mantissa = frac;
    exponent = -1074;
  } else {
    mantissa = frac | (1n << 52n);
    exponent = expBits - 1075;
  }
  // scaled = |x| * 100 = mantissa * 100 * 2^exponent
  const numerator = mantissa * 100n;
  let rounded: bigint;
  if (exponent >= 0) {
    rounded = numerator << BigInt(exponent);
  } else {
    const denominator = 1n << BigInt(-exponent);
    const quotient = numerator / denominator;
    const remainder = numerator % denominator;
    const twice = remainder * 2n;
    if (twice > denominator || (twice === denominator && quotient % 2n === 1n)) {
      rounded = quotient + 1n;
    } else {
      rounded = quotient;
    }
  }
  const digits = rounded.toString().padStart(3, "0");
  const text = `${negative ? "-" : ""}${digits.slice(0, -2)}.${digits.slice(-2)}`;
  return { kind: "float", v: Number(text) };
}

function encodeNum(num: Num): Record<string, unknown> {
  if (num.kind === "int") return { kind: "int", value: num.v.toString() };
  if (num.kind === "float") {
    let text: string;
    if (Number.isNaN(num.v)) text = "nan";
    else if (num.v === Infinity) text = "inf";
    else if (num.v === -Infinity) text = "-inf";
    else if (Object.is(num.v, -0)) text = "-0.0";
    else {
      text = String(num.v);
      if (!/[.e]/.test(text)) text += ".0";
    }
    return { kind: "float", value: text };
  }
  return { kind: "bad", value: "" };
}



// --- name ordering ---------------------------------------------------
// Fact: {name_kind:"str", name_rank} |
// {name_kind:"num", name_num:<num fact>} |
// {name_kind:"none"|"other"}. Python sorted() compares
// str with str and numbers with numbers; anything else
// raises TypeError when compared.
function compareNames(a: Obj, b: Obj): number | null {
  const ka = a.name_kind;
  const kb = b.name_kind;
  if (ka === "str" && kb === "str") {
    return intOr(a.name_rank, 0) - intOr(b.name_rank, 0);
  }
  if (ka === "num" && kb === "num") {
    const na = parseNum(asObj(a.name_num));
    const nb = parseNum(asObj(b.name_num));
    if (na.kind === "bad" || nb.kind === "bad") return null;
    if (na.kind === "int" && nb.kind === "int") {
      return na.v < nb.v ? -1 : na.v > nb.v ? 1 : 0;
    }
    const fa = na.kind === "float" ? na.v : Number(na.v);
    const fb = nb.kind === "float" ? nb.v : Number(nb.v);
    if (Number.isNaN(fa) || Number.isNaN(fb)) return 0;
    return fa < fb ? -1 : fa > fb ? 1 : 0;
  }
  return null;
}

function sortIndices(items: Obj[]): { indices: number[]; error: string | null } {
  const indices = items.map((_, i) => i);
  let error: string | null = null;
  indices.sort((x, y) => {
    if (error) return 0;
    const cmp = compareNames(items[x], items[y]);
    if (cmp === null) {
      error = "TypeError";
      return 0;
    }
    return cmp;
  });
  return { indices, error };
}

// --- ops -------------------------------------------------------------

function treeOp(params: Obj): Record<string, unknown> {
  const teams = asList(params.teams);
  const rootCode = intOr(params.root_code, -2);
  type Node = Record<string, unknown>;
  function build(source: number, stack: number[]): Node {
    const src = teams[source];
    const lookupError = errOr(src.lookup_error);
    const lookup = intOr(src.lookup_index);
    if (lookupError || lookup < 0 || lookup >= teams.length) {
      return { error: lookupError ?? "KeyError" };
    }
    if (stack.includes(lookup)) return { error: "RecursionError" };
    const children: Node[] = [];
    for (let i = 0; i < teams.length; i += 1) {
      if (intOr(teams[i].parent_code, -3) === intOr(src.team_code, -4)) {
        const child = build(i, [...stack, lookup]);
        if (child.error) return child;
        children.push(child);
      }
    }
    const node = teams[lookup];
    const truthyError = errOr(node.manager_truthy_error);
    if (truthyError) return { error: truthyError };
    let managerIndex = -1;
    if (node.manager_truthy === true) {
      const managerError = errOr(node.manager_error);
      if (managerError) return { error: managerError };
      managerIndex = intOr(node.manager_index);
      const roleError = errOr(node.manager_role_error);
      if (managerIndex >= 0 && roleError) return { error: roleError };
    }
    const countError = errOr(node.member_count_error);
    if (countError) return { error: countError };
    return {
      error: null,
      index: lookup,
      manager_index: managerIndex,
      member_count: intOr(node.member_count, 0),
      children,
    };
  }
  const roots: Node[] = [];
  for (let i = 0; i < teams.length; i += 1) {
    if (intOr(teams[i].parent_code, -3) === rootCode) {
      const root = build(i, []);
      if (root.error) return { error: root.error };
      roots.push(root);
    }
  }
  const rootError = errOr(params.root_truthy_error);
  if (rootError) return { error: rootError };
  return {
    error: null,
    root_is_top: params.root_truthy !== true,
    roots,
    total_teams: teams.length,
    total_members: intOr(params.total_members, 0),
  };
}

function teamsOp(params: Obj): Record<string, unknown> {
  const items = asList(params.teams);
  const { indices, error } = sortIndices(items);
  if (error) return { error };
  const counts: number[] = [];
  for (const i of indices) {
    const countError = errOr(items[i].member_count_error);
    if (countError) return { error: countError };
    counts.push(intOr(items[i].member_count, 0));
  }
  return { error: null, indices, member_counts: counts, total: items.length };
}

function membersOp(params: Obj): Record<string, unknown> {
  const items = asList(params.members);
  const teamError = errOr(params.team_truthy_error);
  if (teamError) return { error: teamError };
  let indices = items.map((_, i) => i);
  if (params.team_truthy === true) {
    indices = indices.filter((i) => items[i].team_eq === true);
  }
  const roleError = errOr(params.role_truthy_error);
  if (roleError) return { error: roleError };
  if (params.role_truthy === true) {
    const kept: number[] = [];
    for (const i of indices) {
      const probeError = errOr(items[i].role_error);
      if (probeError) return { error: probeError };
      if (items[i].role_eq === true) kept.push(i);
    }
    indices = kept;
  }
  if (params.is_agent_present === true) {
    indices = indices.filter((i) => items[i].is_agent_eq === true);
  }
  const sorted = sortIndices(indices.map((i) => items[i]));
  if (sorted.error) return { error: sorted.error };
  const ordered = sorted.indices.map((pos) => indices[pos]);
  return { error: null, indices: ordered, total: ordered.length };
}

function addGateOp(params: Obj): Record<string, unknown> {
  const teamError = errOr(params.team_truthy_error);
  if (teamError) return { error: teamError };
  if (params.team_truthy === true) {
    const lookupError = errOr(params.team_error);
    if (lookupError) return { error: lookupError };
    if (params.team_present !== true) return { error: "team_not_found" };
  }
  const roleError = errOr(params.role_error);
  if (roleError) return { error: roleError };
  return {
    error: null,
    role_value: typeof params.role_value === "string"
      ? params.role_value
      : null,
  };
}

function removeGateOp(params: Obj): Record<string, unknown> {
  const memberError = errOr(params.member_error);
  if (memberError) return { error: memberError };
  const truthyError = errOr(params.member_truthy_error);
  if (truthyError) return { error: truthyError };
  if (params.member_present !== true || params.member_truthy !== true) {
    return { error: "member_not_found" };
  }
  const teamError = errOr(params.team_truthy_error);
  if (teamError) return { error: teamError };
  if (params.team_truthy !== true) {
    return { error: null, remove_from_team: false };
  }
  const lookupError = errOr(params.team_lookup_error);
  if (lookupError) return { error: lookupError };
  const containsError = errOr(params.contains_error);
  if (containsError) return { error: containsError };
  return { error: null, remove_from_team: params.contains === true };
}

function rolesOp(params: Obj): Record<string, unknown> {
  const members = asList(params.members);
  const roles = [];
  for (let level = 0; level < 6; level += 1) {
    let count = 0;
    for (const member of members) {
      const eq = Array.isArray(member.role_eq) ? member.role_eq : [];
      if (eq[level] === true) count += 1;
    }
    roles.push({ level, count });
  }
  return { error: null, roles };
}

function divideByCount(num: Num, count: number): Arith {
  if (num.kind === "bad") return { num: BAD, error: "type" };
  if (count === 0) return { num: BAD, error: "zero_division" };
  if (num.kind === "int") return intTrueDivide(num.v, BigInt(count));
  return { num: { kind: "float", v: num.v / count }, error: null };
}

function arithError(error: string): string {
  return error === "overflow"
    ? "OverflowError"
    : error === "zero_division"
      ? "ZeroDivisionError"
      : "TypeError";
}

function capacityOp(params: Obj): Record<string, unknown> {
  const teamError = errOr(params.team_truthy_error);
  if (teamError) return { error: teamError };
  const teamTruthy = params.team_truthy === true;
  const members = asList(params.members).filter(
    (m) => !teamTruthy || m.team_eq === true);
  const total = sumNums(members.map((m) => parseNum(asObj(m.capacity))));
  if (total.error) return { error: arithError(total.error) };
  const totalRounded = pyRound2(total.num);
  let avg: Num = INT_ZERO;
  if (members.length > 0) {
    const divided = divideByCount(total.num, members.length);
    if (divided.error) return { error: arithError(divided.error) };
    avg = pyRound2(divided.num);
  }
  let agentCount = 0;
  for (const member of members) {
    const probeError = errOr(member.is_agent_truthy_error);
    if (probeError) return { error: probeError };
    if (member.is_agent_truthy === true) agentCount += 1;
  }
  const byTeam: Record<string, unknown>[] = [];
  const teams = asList(params.teams);
  for (let t = 0; t < teams.length; t += 1) {
    const team = teams[t];
    if (teamTruthy && team.team_eq !== true) continue;
    const countError = errOr(team.member_count_error);
    if (countError) return { error: countError };
    const memberCount = intOr(team.member_count, 0);
    const truthyError = errOr(team.member_ids_truthy_error);
    if (truthyError) return { error: truthyError };
    let teamAvg: Num = INT_ZERO;
    if (team.member_ids_truthy === true) {
      const capacitiesError = errOr(team.capacities_error);
      if (capacitiesError) return { error: capacitiesError };
      const capacities: Num[] = [];
      for (const slot of asList(team.capacities)) {
        const slotError = errOr(slot.error);
        if (slotError) return { error: slotError };
        if (slot.present !== true) return { error: "KeyError" };
        capacities.push(parseNum(asObj(slot.capacity)));
        // Python sum() consumes the lookup generator lazily:
        // a bad capacity raises before the next lookup runs.
        const prefix = sumNums(capacities);
        if (prefix.error) return { error: arithError(prefix.error) };
      }
      const summed = sumNums(capacities);
      if (summed.error) return { error: arithError(summed.error) };
      const divided = divideByCount(summed.num, memberCount);
      if (divided.error) return { error: arithError(divided.error) };
      teamAvg = pyRound2(divided.num);
    }
    byTeam.push({
      team_index: t,
      members: memberCount,
      avg_capacity: encodeNum(teamAvg),
    });
  }
  return {
    error: null,
    scope_is_org: !teamTruthy,
    total_members: members.length,
    total_capacity_pct: encodeNum(totalRounded),
    avg_capacity_pct: encodeNum(avg),
    agent_count: agentCount,
    human_count: members.length - agentCount,
    by_team: byTeam,
  };
}

function performanceOp(params: Obj): Record<string, unknown> {
  const teamError = errOr(params.team_truthy_error);
  if (teamError) return { error: teamError };
  return { error: null, scope_is_org: params.team_truthy !== true };
}

// --- dispatch -------------------------------------------------------

export interface OrgCliRequest {
  space_id: string;
  method: string;
  params: Record<string, unknown>;
}

function guardSpace(envelopeSpace: string, claimed: unknown): void {
  if (claimed === undefined || claimed === null || claimed === "") return;
  if (String(claimed).trim() !== envelopeSpace) {
    fail("space_mismatch", "payload space does not match envelope space");
  }
}

export function dispatchOrgCli(
  request: OrgCliRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.org_cli_space_id);
  switch (request.method) {
    case "tree":
      return treeOp(params);
    case "teams":
      return teamsOp(params);
    case "members":
      return membersOp(params);
    case "add_gate":
      return addGateOp(params);
    case "remove_gate":
      return removeGateOp(params);
    case "roles":
      return rolesOp(params);
    case "capacity":
      return capacityOp(params);
    case "performance":
      return performanceOp(params);
    default:
      return fail(
        "unknown_method",
        `unknown org cli method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as OrgCliRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchOrgCli(request),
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
