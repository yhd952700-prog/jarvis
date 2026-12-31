// Desktop firewall read-only inspection
// judgement core: the deterministic verdicts
// behind inspect_firewall in
// src/desktop/firewall.py (read by the desktop
// CLI and the diagnostics bundle) -- PowerShell
// run-result pick (non-Windows / exception /
// stderr / exit-code / stdout), JSON list-parse
// acceptance and dict-item keep selection,
// allow-rule answer pick, PowerShell truthy and
// network-category picks, and the final
// risk / reason / error / guidance ordering.
// The former Python judgement in
// src/desktop/firewall.py is deleted; this core
// is the ONE authority. It stores nothing and
// reads nothing -- Python probes only (os.name,
// subprocess PowerShell read-only queries, json)
// and extracts typed facts. Profile/network
// names, addresses, ports and error message text
// never cross IPC; the Python adapter refills
// the exact old values locally per this verdict.
// A core outage fails closed: no verdict is
// fabricated. The tool never modifies the
// firewall; that policy constant stays Python.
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
// Python probe execution stays Python (subprocess,
// json -- mature stdlib, no second parser here);
// only typed facts enter IPC. Quirks preserved:
// a JSON dict answer wraps to a one-item list,
// non-dict list items are dropped, the parse
// error is discarded by the list-query caller,
// NetworkCategory integers map 0/1/2 to
// Public/Private/DomainAuthenticated with the
// string form as fallback, a public network
// forces high risk, the medium firewall-without-
// allow-rule verdict never overrides high, and
// query errors keep probe order. Unknown methods
// and malformed facts are refused, never faked.
//
// Space guard layer + JSON dispatch are the JARVIS
// seam: the firewall inspection is not bound to
// a Space, so calls travel under the
// global_legacy envelope; a payload claiming a
// Space must claim the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class DesktopFirewallCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "DesktopFirewallCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new DesktopFirewallCoreError(reason, message, params);
}

type Verdict = Record<string, unknown>;

function asObj(value: unknown): Record<string, unknown> {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : {};
}

function badFacts(fact: string): never {
  return fail(
    "bad_facts", `desktop firewall fact ${fact} is not valid`);
}

// A staged probe fact: boolean when the old code
// reached that probe, null when it short-circuited
// before it. Anything else is malformed.
function stagedBool(
  params: Record<string, unknown>,
  name: string,
): boolean | null {
  const value = params[name];
  if (value === null || value === undefined) return null;
  if (typeof value !== "boolean") return badFacts(name);
  return value;
}

function reqBool(
  params: Record<string, unknown>,
  name: string,
): boolean {
  const value = stagedBool(params, name);
  if (value === null) return badFacts(name);
  return value;
}

function judgeRunResult(
  params: Record<string, unknown>,
): Verdict {
  const isNt = reqBool(params, "is_nt");
  const outcome = params.run_outcome;
  if (outcome !== "not_run" && outcome !== "error"
      && outcome !== "ok") {
    return badFacts("run_outcome");
  }
  const returncodeZero = stagedBool(params, "returncode_zero");
  const stderrTruthy = stagedBool(params, "stderr_truthy");
  if (!isNt) {
    if (outcome !== "not_run" || returncodeZero !== null
        || stderrTruthy !== null) {
      return badFacts("run_outcome");
    }
    return { pick: "non_windows" };
  }
  if (outcome === "not_run") return badFacts("run_outcome");
  if (outcome === "error") {
    if (returncodeZero !== null || stderrTruthy !== null) {
      return badFacts("returncode_zero");
    }
    return { pick: "exception" };
  }
  if (returncodeZero === null) return badFacts("returncode_zero");
  if (returncodeZero) {
    if (stderrTruthy !== null) return badFacts("stderr_truthy");
    return { pick: "stdout" };
  }
  if (stderrTruthy === null) return badFacts("stderr_truthy");
  return { pick: stderrTruthy ? "stderr" : "exit_code" };
}

function judgeParseList(
  params: Record<string, unknown>,
): Verdict {
  const textTruthy = reqBool(params, "text_truthy");
  const outcome = params.parse_outcome;
  if (outcome !== "not_parsed" && outcome !== "decode_error"
      && outcome !== "value") {
    return badFacts("parse_outcome");
  }
  const isDict = stagedBool(params, "value_is_dict");
  const isList = stagedBool(params, "value_is_list");
  const itemIsDict = params.item_is_dict;
  if (!textTruthy) {
    if (outcome !== "not_parsed" || isDict !== null
        || isList !== null || itemIsDict !== null
        && itemIsDict !== undefined) {
      return badFacts("parse_outcome");
    }
    return { pick: "empty", keep_indices: [] };
  }
  if (outcome === "not_parsed") return badFacts("parse_outcome");
  if (outcome === "decode_error") {
    if (isDict !== null || isList !== null
        || itemIsDict !== null && itemIsDict !== undefined) {
      return badFacts("value_is_dict");
    }
    return { pick: "decode_error", keep_indices: [] };
  }
  if (isDict === null) return badFacts("value_is_dict");
  if (isList === null) return badFacts("value_is_list");
  if (isDict && isList) return badFacts("value_is_list");
  if (!isDict && !isList) {
    if (itemIsDict !== null && itemIsDict !== undefined) {
      return badFacts("item_is_dict");
    }
    return { pick: "not_list", keep_indices: [] };
  }
  if (!Array.isArray(itemIsDict)
      || itemIsDict.some((v) => typeof v !== "boolean")) {
    return badFacts("item_is_dict");
  }
  if (isDict && (itemIsDict.length !== 1
      || itemIsDict[0] !== true)) {
    return badFacts("item_is_dict");
  }
  const keep: number[] = [];
  itemIsDict.forEach((flag, index) => {
    if (flag) keep.push(index);
  });
  return { pick: "items", keep_indices: keep };
}

function judgeAllowRule(
  params: Record<string, unknown>,
): Verdict {
  const outIsNone = reqBool(params, "out_is_none");
  const normalizedEqTrue = stagedBool(
    params, "normalized_eq_true");
  if (outIsNone) {
    if (normalizedEqTrue !== null) {
      return badFacts("normalized_eq_true");
    }
    return { found: null };
  }
  if (normalizedEqTrue === null) {
    return badFacts("normalized_eq_true");
  }
  return { found: normalizedEqTrue };
}

function judgeTruthy(
  params: Record<string, unknown>,
): Verdict {
  // Old short-circuit order: identity True, then
  // == 1, then the string form in {"true", "1"}.
  const isTrue = reqBool(params, "is_true");
  const eqOne = stagedBool(params, "eq_one_truthy");
  const strInSet = stagedBool(params, "str_in_set");
  // The old ``or`` chain returned the == 1 result
  // itself, so the adapter refills that exact
  // value when the eq_one stage wins.
  if (isTrue) {
    if (eqOne !== null || strInSet !== null) {
      return badFacts("eq_one_truthy");
    }
    return { truthy: true, pick: "is_true" };
  }
  if (eqOne === null) return badFacts("eq_one_truthy");
  if (eqOne) {
    if (strInSet !== null) return badFacts("str_in_set");
    return { truthy: true, pick: "eq_one" };
  }
  if (strInSet === null) return badFacts("str_in_set");
  return { truthy: strInSet, pick: "str_set" };
}

function judgeNetworkCategory(
  params: Record<string, unknown>,
): Verdict {
  const isStr = reqBool(params, "value_is_str");
  const strTruthy = stagedBool(params, "str_truthy");
  const eq = [
    stagedBool(params, "eq_0"),
    stagedBool(params, "eq_1"),
    stagedBool(params, "eq_2"),
  ];
  if (!isStr && strTruthy !== null) {
    return badFacts("str_truthy");
  }
  if (isStr && strTruthy === null) {
    return badFacts("str_truthy");
  }
  if (isStr && strTruthy) {
    if (eq.some((v) => v !== null)) return badFacts("eq_0");
    return { pick: "value" };
  }
  // Mapping lookup stage: exactly the equality
  // facts the old dict lookup could observe.
  if (eq.some((v) => v === null)) return badFacts("eq_0");
  const hits = eq.filter((v) => v).length;
  if (hits > 1) return badFacts("eq_1");
  if (eq[0]) return { pick: "public" };
  if (eq[1]) return { pick: "private" };
  if (eq[2]) return { pick: "domain" };
  return { pick: "str_value" };
}

function judgeInspect(
  params: Record<string, unknown>,
): Verdict {
  const isNt = reqBool(params, "is_nt");
  const profilesError = reqBool(params, "profiles_error");
  const networksError = reqBool(params, "networks_error");
  const enabledAny = reqBool(params, "enabled_any");
  const publicAny = reqBool(params, "public_any");
  const portTruthy = reqBool(params, "port_truthy");
  const listenersError = stagedBool(params, "listeners_error");
  const listenersAny = stagedBool(params, "listeners_any");
  const subsetLoopback = stagedBool(
    params, "addresses_subset_loopback");
  const allowError = stagedBool(params, "allow_error");
  const allowState = params.allow_state;
  if (!portTruthy) {
    if (listenersError !== null || listenersAny !== null
        || subsetLoopback !== null || allowError !== null
        || allowState !== null && allowState !== undefined) {
      return badFacts("listeners_error");
    }
  } else {
    if (listenersError === null) {
      return badFacts("listeners_error");
    }
    if (listenersAny === null) return badFacts("listeners_any");
    if (allowError === null) return badFacts("allow_error");
    if (allowState !== "none" && allowState !== "false"
        && allowState !== "true") {
      return badFacts("allow_state");
    }
    if (!listenersAny && subsetLoopback !== null) {
      return badFacts("addresses_subset_loopback");
    }
    if (listenersAny && subsetLoopback === null) {
      return badFacts("addresses_subset_loopback");
    }
  }
  const errors: string[] = [];
  if (profilesError) errors.push("profiles");
  if (networksError) errors.push("networks");
  if (portTruthy && listenersError) errors.push("listeners");
  if (portTruthy && allowError) errors.push("allow_rule");
  const reasons: string[] = [];
  let risk = "low";
  if (portTruthy && !listenersAny) {
    risk = "high";
    reasons.push("no_listener");
  } else if (portTruthy && listenersAny) {
    if (subsetLoopback) {
      risk = "high";
      reasons.push("loopback_only");
    } else {
      reasons.push("listening");
    }
  }
  if (publicAny) {
    risk = "high";
    reasons.push("public_network");
  }
  if (enabledAny && portTruthy && allowState === "false"
      && risk !== "high") {
    risk = "medium";
    reasons.push("no_allow_rule");
  }
  if (enabledAny && portTruthy && allowState === "true") {
    reasons.push("allow_rule_found");
  }
  return {
    supported: isNt,
    risk,
    reason_codes: reasons,
    error_codes: errors,
    guidance_pick: portTruthy ? "port" : "fallback",
    auto_modify: false,
  };
}

function judge(
  method: string,
  params: Record<string, unknown>,
): Verdict {
  if (method === "run_result") return judgeRunResult(params);
  if (method === "parse_list") return judgeParseList(params);
  if (method === "allow_rule") return judgeAllowRule(params);
  if (method === "truthy") return judgeTruthy(params);
  if (method === "network_category") {
    return judgeNetworkCategory(params);
  }
  if (method === "inspect") return judgeInspect(params);
  return fail(
    "unknown_method",
    `unknown desktop firewall method: ${method}`);
}

export interface DesktopFirewallRequest {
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

export function dispatchDesktopFirewall(
  request: DesktopFirewallRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.firewall_space_id);
  return judge(String(request.method), params);
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as DesktopFirewallRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true, result: dispatchDesktopFirewall(request),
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
