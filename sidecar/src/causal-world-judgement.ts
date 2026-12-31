// Causal-world judgement core: the deterministic
// verdicts behind src/intelligence/causal_world.py
// -- causal_check (edges must be [from, to] string
// pairs, treatment/outcome must appear in the
// graph, a cycle / fewer than 30 samples /
// undeclared confounders / no refutation each add
// a reason in that order, identifiable only with
// no reasons, effect estimate always null) and
// state_sandbox (initial state required, finite
// numbers only, each transition needs a deltas
// object, unknown state keys refused, guarded
// keys never go negative, trace of every state;
// explicitly not a world model). The former Python
// judgement is deleted; this core is the ONE
// authority. It stores nothing and reads nothing
// -- Python keeps the probes as the data plane,
// staged in the legacy order (space gate, per-edge
// shape then commit, treatment then outcome,
// sample gate, confounder/refutation truthiness;
// initial gate, per-entry key/format/finite
// probes, transitions gate, guard set, per-step
// gate, per-delta key/finite/guard probes) and
// extracting typed facts only: node/key indices,
// probe outcomes, exact IEEE-754 bit patterns.
// Edge names, state keys and payload text never
// cross IPC; error text is rendered locally. A
// core outage fails closed: no verdict is
// fabricated either way. Cold path only: the
// intelligence API causal/sandbox endpoints, never
// a render or request loop.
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
// judgement): the rules are JARVIS's own causal
// guard / sandbox, moved here verbatim. Quirks
// preserved: reasons accumulate in legacy order
// and identifiable is exactly "no reasons"; the
// sample floor is strict (< 30 insufficient, 30
// passes) with bool/non-int/negative samples
// refused before confounder/refutation probes;
// sandbox numbers must be finite int/float (bool
// refused), state values are Python doubles added
// in delta order, the nonnegative guard is checked
// after each single delta (a later delta in the
// same step cannot rescue an intermediate
// negative), duplicate initial keys overwrite in
// place, and probe errors captured by the adapter
// raise only where legacy raised them, in legacy
// order. Narrowing registered: node/key identity
// is the exact stored string value the adapter
// indexes, so overridden hash/equality on string
// subclasses is not honoured; cycle detection is
// iterative here where legacy recursed, so a graph
// deep enough to exhaust the Python recursion
// limit now yields a verdict instead of
// RecursionError (the cyclic boolean itself is
// order-independent and unchanged).
//
// Space guard layer + JSON dispatch are the
// JARVIS seam: judgement travels under the
// caller's real Space envelope (an invalid Space
// claim travels under global_legacy so this core
// refuses it); a payload claiming a Space must
// claim the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class CausalWorldCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "CausalWorldCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new CausalWorldCoreError(reason, message, params);
}

type Verdict = Record<string, unknown>;

function asObj(value: unknown): Record<string, unknown> {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : {};
}

function errorSource(params: Record<string, unknown>): string | null {
  const value = params.error_source;
  if (value === null || value === undefined) return null;
  if (typeof value !== "string" || !value) {
    return fail(
      "bad_facts",
      "causal world error_source is not a string",
    );
  }
  return value;
}

function boolFact(
  params: Record<string, unknown>,
  key: string,
): boolean | null {
  const value = params[key];
  if (value === null || value === undefined) return null;
  if (typeof value !== "boolean") {
    return fail(
      "bad_facts",
      `causal world fact ${key} is not a boolean`,
    );
  }
  return value;
}

function needBool(
  params: Record<string, unknown>,
  key: string,
): boolean {
  const value = boolFact(params, key);
  if (value === null) {
    return fail("bad_facts", `causal world fact ${key} is missing`);
  }
  return value;
}

function intFact(
  params: Record<string, unknown>,
  key: string,
): number {
  const value = params[key];
  if (
    typeof value !== "number" || !Number.isInteger(value) ||
    value < -1
  ) {
    return fail(
      "bad_facts",
      `causal world fact ${key} is not an index`,
    );
  }
  return value;
}

function indexList(
  params: Record<string, unknown>,
  key: string,
): number[] {
  const value = params[key];
  if (!Array.isArray(value)) {
    return fail(
      "bad_facts",
      `causal world fact ${key} is not a list`,
    );
  }
  return value.map((item, i) => {
    if (
      typeof item !== "number" || !Number.isInteger(item) ||
      item < -1
    ) {
      return fail(
        "bad_facts",
        `causal world fact ${key}[${i}] is not an index`,
      );
    }
    return item;
  });
}

const UINT = /^(0|[1-9][0-9]*)$/;

// Exact double from its IEEE-754 bit pattern
// (decimal string of the unsigned 64-bit pattern).
function doubleFromBits(raw: unknown, key: string): number {
  if (typeof raw !== "string" || !UINT.test(raw)) {
    return fail(
      "bad_facts",
      `causal world fact ${key} is not a bit pattern`,
    );
  }
  const bits = BigInt(raw);
  if (bits > 0xffffffffffffffffn) {
    return fail(
      "bad_facts",
      `causal world fact ${key} is not a bit pattern`,
    );
  }
  const view = new DataView(new ArrayBuffer(8));
  view.setBigUint64(0, bits);
  return view.getFloat64(0);
}

function bitsOf(value: number): string {
  const view = new DataView(new ArrayBuffer(8));
  view.setFloat64(0, value);
  return view.getBigUint64(0).toString();
}

// A converted float fact: class plus exact bits.
function floatFact(
  params: Record<string, unknown>,
  key: string,
): number {
  const obj = asObj(params[key]);
  const cls = obj.cls;
  if (
    cls !== "finite" && cls !== "nan" &&
    cls !== "inf" && cls !== "-inf"
  ) {
    return fail(
      "bad_facts",
      `causal world fact ${key} has unknown class: ${String(cls)}`,
    );
  }
  const value = doubleFromBits(obj.bits, key);
  const actual = Number.isNaN(value)
    ? "nan"
    : value === Infinity
      ? "inf"
      : value === -Infinity
        ? "-inf"
        : "finite";
  if (actual !== cls) {
    return fail(
      "bad_facts",
      `causal world fact ${key} class disagrees with bits`,
    );
  }
  return value;
}

function bitsList(
  params: Record<string, unknown>,
  key: string,
): string[] {
  const value = params[key];
  if (!Array.isArray(value)) {
    return fail(
      "bad_facts",
      `causal world fact ${key} is not a list`,
    );
  }
  return value.map((item, i) => {
    doubleFromBits(item, `${key}[${i}]`);
    return item as string;
  });
}

function raiseVerdict(source: string): Verdict {
  return { action: "raise", source };
}

// Shared space gate: the adapter probed
// isinstance/strip in legacy order; this core
// decides the refusal.
function spacePhase(params: Record<string, unknown>): Verdict {
  const source = errorSource(params);
  if (source !== null) return raiseVerdict(source);
  const kind = params.space_kind;
  if (kind === "ok") return { action: "proceed" };
  if (kind === "not_str" || kind === "blank") {
    return { action: "refuse_space" };
  }
  return fail(
    "bad_facts",
    `causal world space_kind is unknown: ${String(kind)}`,
  );
}

// finite_number judgement: bool/non-number refused
// as must-be-number, non-finite as must-be-finite;
// the adapter only probed float() where legacy
// reached it, and a conversion error raises there.
function numberVerdict(
  params: Record<string, unknown>,
): Verdict | { value: number } {
  const kind = params.value_kind;
  if (kind === "bool" || kind === "other") {
    return { action: "refuse_number" };
  }
  if (kind !== "int" && kind !== "float") {
    return fail(
      "bad_facts",
      `causal world value_kind is unknown: ${String(kind)}`,
    );
  }
  const value = floatFact(params, "value");
  if (!Number.isFinite(value)) {
    return { action: "refuse_finite" };
  }
  return { value };
}

function causalJudge(params: Record<string, unknown>): Verdict {
  const phase = params.phase;
  switch (phase) {
    case "space":
      return spacePhase(params);
    case "edges_gate": {
      const source = errorSource(params);
      if (source !== null) return raiseVerdict(source);
      return needBool(params, "edges_is_list")
        ? { action: "proceed" }
        : { action: "refuse_edges_list" };
    }
    case "edge_shape": {
      const source = errorSource(params);
      if (source !== null) return raiseVerdict(source);
      if (!needBool(params, "is_pair_type")) {
        return { action: "refuse_edge_pair" };
      }
      if (intFact(params, "pair_len") !== 2) {
        return { action: "refuse_edge_pair" };
      }
      const elems = params.elems;
      if (!Array.isArray(elems) || elems.length > 2) {
        return fail(
          "bad_facts",
          "causal world elems is not a pair probe list",
        );
      }
      for (const raw of elems) {
        const elem = asObj(raw);
        if (!needBool(elem, "is_str")) {
          return { action: "refuse_edge_pair" };
        }
        if (!needBool(elem, "strip_truthy")) {
          return { action: "refuse_edge_pair" };
        }
      }
      if (elems.length !== 2) {
        return fail(
          "bad_facts",
          "causal world elems probe list is short",
        );
      }
      return { action: "proceed" };
    }
    case "edge_commit": {
      const source = errorSource(params);
      if (source !== null) return raiseVerdict(source);
      intFact(params, "from_index");
      intFact(params, "to_index");
      return { action: "proceed" };
    }
    case "name": {
      const source = errorSource(params);
      if (source !== null) return raiseVerdict(source);
      if (!needBool(params, "is_str")) {
        return { action: "refuse_name" };
      }
      if (intFact(params, "node_index") < 0) {
        return { action: "refuse_name" };
      }
      return { action: "proceed" };
    }
    case "sample_gate": {
      const source = errorSource(params);
      if (source !== null) return raiseVerdict(source);
      if (needBool(params, "is_bool")) {
        return { action: "refuse_sample" };
      }
      if (!needBool(params, "is_int")) {
        return { action: "refuse_sample" };
      }
      if (needBool(params, "lt_zero")) {
        return { action: "refuse_sample" };
      }
      return { action: "proceed" };
    }
    case "causal_final": {
      const source = errorSource(params);
      if (source !== null) return raiseVerdict(source);
      const pairsRaw = params.pairs;
      if (!Array.isArray(pairsRaw)) {
        return fail("bad_facts", "causal world pairs is not a list");
      }
      const adjacency = new Map<number, Set<number>>();
      const nodes: number[] = [];
      const ensure = (node: number) => {
        if (!adjacency.has(node)) {
          adjacency.set(node, new Set());
          nodes.push(node);
        }
      };
      for (const raw of pairsRaw) {
        if (!Array.isArray(raw) || raw.length !== 2) {
          return fail(
            "bad_facts",
            "causal world pair is not an index pair",
          );
        }
        const from = raw[0];
        const to = raw[1];
        if (
          typeof from !== "number" || !Number.isInteger(from) ||
          from < 0 || typeof to !== "number" ||
          !Number.isInteger(to) || to < 0
        ) {
          return fail(
            "bad_facts",
            "causal world pair is not an index pair",
          );
        }
        ensure(from);
        adjacency.get(from)?.add(to);
        ensure(to);
      }
      // Iterative DFS cycle detection; the cyclic
      // boolean is the legacy verdict (legacy
      // recursed over a Python set, whose order
      // cannot change whether a cycle exists).
      const state = new Map<number, number>();
      let cyclic = false;
      for (const start of nodes) {
        if (cyclic) break;
        if ((state.get(start) ?? 0) !== 0) continue;
        const stack: [number, Iterator<number>][] = [
          [start, (adjacency.get(start) ?? new Set()).values()],
        ];
        state.set(start, 1);
        while (stack.length > 0 && !cyclic) {
          const top = stack[stack.length - 1];
          const next = top[1].next();
          if (next.done) {
            state.set(top[0], 2);
            stack.pop();
            continue;
          }
          const node = next.value;
          const mark = state.get(node) ?? 0;
          if (mark === 1) {
            cyclic = true;
          } else if (mark === 0) {
            state.set(node, 1);
            stack.push([
              node,
              (adjacency.get(node) ?? new Set()).values(),
            ]);
          }
        }
      }
      const reasons: string[] = [];
      if (cyclic) reasons.push("graph_has_cycle");
      if (needBool(params, "sample_lt_floor")) {
        reasons.push("insufficient_samples");
      }
      if (!needBool(params, "confounders_truthy")) {
        reasons.push("confounders_not_declared");
      }
      if (!needBool(params, "refutation_truthy")) {
        reasons.push("refutation_not_done");
      }
      return {
        action: "verdict",
        identifiable: reasons.length === 0,
        reasons,
        effect_estimate: null,
        needs_symbolic_library: true,
        library_trigger: "DoWhy (MIT) isolated analysis POC",
      };
    }
    default:
      return fail(
        "bad_facts",
        `unknown causal world phase: ${String(phase)}`,
      );
  }
}

function sandboxJudge(params: Record<string, unknown>): Verdict {
  const phase = params.phase;
  switch (phase) {
    case "space":
      return spacePhase(params);
    case "initial_gate": {
      const source = errorSource(params);
      if (source !== null) return raiseVerdict(source);
      if (!needBool(params, "is_dict")) {
        return { action: "refuse_initial" };
      }
      if (!needBool(params, "truthy")) {
        return { action: "refuse_initial" };
      }
      return { action: "proceed" };
    }
    case "initial_entry": {
      const source = errorSource(params);
      if (source !== null) return raiseVerdict(source);
      const keyIndex = intFact(params, "key_index");
      const stateBits = bitsList(params, "state_bits");
      if (keyIndex < 0 || keyIndex > stateBits.length) {
        return fail(
          "bad_facts",
          "causal world key_index is out of range",
        );
      }
      const verdict = numberVerdict(params);
      if ("action" in verdict) return verdict;
      const next = [...stateBits];
      if (keyIndex === next.length) {
        next.push(bitsOf(verdict.value));
      } else {
        next[keyIndex] = bitsOf(verdict.value);
      }
      return { action: "proceed", state_bits: next };
    }
    case "transitions_gate": {
      const source = errorSource(params);
      if (source !== null) return raiseVerdict(source);
      return needBool(params, "is_list")
        ? { action: "proceed" }
        : { action: "refuse_transitions" };
    }
    case "guard": {
      const source = errorSource(params);
      if (source !== null) return raiseVerdict(source);
      indexList(params, "guard_indices");
      return { action: "proceed" };
    }
    case "step_gate": {
      const source = errorSource(params);
      if (source !== null) return raiseVerdict(source);
      if (!needBool(params, "is_dict")) {
        return { action: "refuse_step" };
      }
      if (!needBool(params, "deltas_is_dict")) {
        return { action: "refuse_step" };
      }
      return { action: "proceed" };
    }
    case "delta": {
      const source = errorSource(params);
      if (source !== null) return raiseVerdict(source);
      const keyIndex = intFact(params, "key_index");
      const stateBits = bitsList(params, "state_bits");
      const guard = indexList(params, "guard_indices");
      if (keyIndex < 0 || keyIndex >= stateBits.length) {
        return { action: "refuse_unknown_key" };
      }
      const verdict = numberVerdict(params);
      if ("action" in verdict) return verdict;
      const current = doubleFromBits(
        stateBits[keyIndex],
        "state_bits[key_index]",
      );
      // Python double addition, in delta order.
      const updated = current + verdict.value;
      if (guard.includes(keyIndex) && updated < 0) {
        return { action: "refuse_negative" };
      }
      const next = [...stateBits];
      next[keyIndex] = bitsOf(updated);
      return { action: "proceed", state_bits: next };
    }
    case "sandbox_final": {
      const source = errorSource(params);
      if (source !== null) return raiseVerdict(source);
      intFact(params, "key_count");
      intFact(params, "step_count");
      return {
        action: "verdict",
        kind: "deterministic_sandbox",
        is_world_model: false,
      };
    }
    default:
      return fail(
        "bad_facts",
        `unknown causal world phase: ${String(phase)}`,
      );
  }
}

export interface CausalWorldRequest {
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

export function dispatchCausalWorld(
  request: CausalWorldRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.causal_world_space_id);
  switch (request.method) {
    case "causal_check":
      return causalJudge(params);
    case "state_sandbox":
      return sandboxJudge(params);
    default:
      return fail(
        "unknown_method",
        `unknown causal world method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as CausalWorldRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchCausalWorld(request),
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
