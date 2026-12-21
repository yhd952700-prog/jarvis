// Daily summary core: the one-day aggregation judgement
// for the owner daily summary (target-day outputs and
// token total, worked-bot selection, done/blocked audit
// event classification, and the human event-name
// selection for the owner text), as deterministic
// verdicts. This core stores nothing and reads nothing
// -- Python keeps the data sources (usage rows, audit
// events, pending inbox), the archive/scheduler, the
// owner-text rendering, and every bot name as single
// truth, and passes typed facts only: is-target-day
// booleans, numeric value facts, identity-encoded bot
// codes with sort ranks, and the system outcome /
// event-type strings. Bot names, item ids/titles,
// audit principals and credentials never cross IPC.
//
// Upstream provenance: validator judgement form after
// Paperclip (MIT, commit 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77)
// packages/shared/src/validators/*. Directory-level licence:
// packages/shared/package.json declares "license": "MIT",
// covered by the repository root LICENSE (MIT); no upstream
// root NOTICE, and no enterprise/ee/AGPL/BSL/SSPL paths. See
// sidecar/NOTICE.md and compliance/DUAL-ENGINE-SBOM.json.
//
// JARVIS adaptations, registered not hidden (carried over
// from the deleted Python judgement in
// src/tasks/daily_summary.py build_daily_summary):
// - The rules are JARVIS's own judgement, moved here
//   verbatim so the verdict has ONE authority; the Python
//   copy is deleted. Quirks preserved: per target-day row
//   int(total_tokens or (int(tokens_in or 0) +
//   int(tokens_out or 0))) -- a truthy total converts
//   alone (bool is 1, float toward zero, numeric strings
//   with Python int(str) rules, infinity/nan/unparseable
//   and truthy non-numeric values report the Python
//   error name in row order, in before out), a falsy
//   total falls to the in+out sum; outputs count
//   target-day rows; worked bots are the unique truthy
//   actors of target-day rows in name order (identity
//   codes sorted by the adapter's name rank); audit
//   events on the target day excluding state_change
//   classify by outcome deny/denied/blocked/failure
//   into blocked (empty label included) else into done
//   (non-empty label, first-seen order, de-duplicated);
//   caller-supplied blocked labels merge in and the
//   blocked verdict is the sorted unique set; human
//   names map event codes through the owner label table
//   (unknown codes read as other operations),
//   de-duplicated in order, capped at ten. The token
//   total returns as a decimal string so big integers
//   survive. Non-string outcome/event-type/blocked
//   values are outside the typed surface: the adapter
//   sends "" for non-string outcome/event-type and the
//   string form of a non-string blocked label.
// - Space guard layer + JSON dispatch are the JARVIS seam:
//   the signed envelope Space must match the params Space
//   (enforced in server.ts), and a payload claiming a
//   Space must claim the envelope Space. Calls travel
//   under the global_legacy bucket, which grants nothing
//   (the summary is for the local owner). Sidecar
//   unavailable fails closed in Python: the call raises,
//   no summary verdict is fabricated.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export const GLOBAL_SPACE = "global_legacy";

export class DailySummaryCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;

  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "DailySummaryCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new DailySummaryCoreError(reason, message, params);
}

type Obj = Record<string, unknown>;

function asObj(value: unknown): Obj {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? (value as Obj)
    : {};
}

interface Fact {
  kind: string;
  value: unknown;
  truthy: boolean;
}

function asFact(raw: unknown): Fact {
  const obj = asObj(raw);
  return {
    kind: typeof obj.kind === "string" ? obj.kind : "other",
    value: obj.value,
    truthy: obj.truthy === true,
  };
}

const PY_WHITESPACE = new Set([
  " ", "\t", "\n", "\v", "\f", "\r", "\u001c", "\u001d", "\u001e",
  "\u001f", "\u0085", "\u00a0", "\u1680", "\u2000", "\u2001", "\u2002",
  "\u2003", "\u2004", "\u2005", "\u2006", "\u2007", "\u2008", "\u2009",
  "\u200a", "\u2028", "\u2029", "\u202f", "\u205f", "\u3000",
]);

const ND_ZERO_STARTS: ReadonlyArray<number> = [
  0x30, 0x660, 0x6f0, 0x7c0, 0x966, 0x9e6, 0xa66, 0xae6, 0xb66, 0xbe6,
  0xc66, 0xce6, 0xd66, 0xde6, 0xe50, 0xed0, 0xf20, 0x1040, 0x1090,
  0x17e0, 0x1810, 0x1946, 0x19d0, 0x1a80, 0x1a90, 0x1b50, 0x1bb0,
  0x1c40, 0x1c50, 0xa620, 0xa8d0, 0xa900, 0xa9d0, 0xa9f0, 0xaa50,
  0xabf0, 0xff10, 0x104a0, 0x10d30, 0x11066, 0x110f0, 0x11136,
  0x111d0, 0x112f0, 0x11450, 0x114d0, 0x11650, 0x116c0, 0x11730,
  0x118e0, 0x11950, 0x11c50, 0x11d50, 0x11da0, 0x11f50, 0x16a60,
  0x16ac0, 0x16b50, 0x1d7ce, 0x1d7d8, 0x1d7e2, 0x1d7ec, 0x1d7f6,
  0x1e140, 0x1e2f0, 0x1e4f0, 0x1e950, 0x1fbf0,
];

function ndDigit(ch: string): number | null {
  const cp = ch.codePointAt(0);
  if (cp === undefined) return null;
  for (const start of ND_ZERO_STARTS) {
    if (cp >= start && cp <= start + 9) return cp - start;
  }
  return null;
}

// Python int(str), exact: strip, optional sign, decimal
// digits with single underscores strictly between digits,
// 4300-digit conversion limit.
function parsePythonIntExact(raw: string): bigint | null {
  const chars = Array.from(raw);
  let lo = 0;
  let hi = chars.length;
  while (lo < hi && PY_WHITESPACE.has(chars[lo])) lo += 1;
  while (hi > lo && PY_WHITESPACE.has(chars[hi - 1])) hi -= 1;
  if (lo >= hi) return null;
  let sign = 1n;
  if (chars[lo] === "+" || chars[lo] === "-") {
    sign = chars[lo] === "-" ? -1n : 1n;
    lo += 1;
  }
  if (lo >= hi) return null;
  let digits = 0;
  let value = 0n;
  let prevDigit = false;
  for (let i = lo; i < hi; i += 1) {
    const ch = chars[i];
    if (ch === "_") {
      if (!prevDigit || i + 1 >= hi || ndDigit(chars[i + 1]) === null) {
        return null;
      }
      prevDigit = false;
      continue;
    }
    const digit = ndDigit(ch);
    if (digit === null) return null;
    digits += 1;
    if (digits > 4300) return null;
    value = value * 10n + BigInt(digit);
    prevDigit = true;
  }
  if (!prevDigit) return null;
  return sign * value;
}

// Python int(value or 0): falsy short-circuits to 0 before
// any conversion; the error name is what the old outer
// except recorded as error:<name>.
function pyIntOrZero(fact: Fact): bigint | string {
  if (!fact.truthy) return 0n;
  if (fact.kind === "bool") return 1n;
  if (fact.kind === "int" && typeof fact.value === "string") {
    try {
      return BigInt(fact.value);
    } catch {
      return "ValueError";
    }
  }
  if (fact.kind === "float") {
    if (fact.value === "inf" || fact.value === "-inf") return "OverflowError";
    if (fact.value === "nan") return "ValueError";
    if (typeof fact.value === "number") return BigInt(Math.trunc(fact.value));
    return "ValueError";
  }
  if (fact.kind === "string" && typeof fact.value === "string") {
    return parsePythonIntExact(fact.value) ?? "ValueError";
  }
  if (fact.kind === "bytes" && typeof fact.value === "string") {
    // Python int(bytes): ASCII digits/whitespace only --
    // the Unicode whitespace/digit acceptance of int(str)
    // does not apply (latin-1 carrier from the adapter).
    if (/[^\x00-\x7f]/.test(fact.value)) return "ValueError";
    const ascii = fact.value.replace(/[\u0085\u00a0]/g, "\u0000");
    return parsePythonIntExact(ascii) ?? "ValueError";
  }
  return "TypeError";
}


const EVENT_TYPE_LABELS: Record<string, string> = {
  access_allowed: "放行访问",
  access_check: "访问检查",
  access_denied: "拒绝访问",
  authority_confirm_disabled: "关闭权限确认",
  authority_confirm_restored: "恢复权限确认",
  authority_irreversible_allowed: "放行不可逆操作",
  authority_mode_changed: "权限模式变更",
  authority_protected_path_denied: "拦截受保护路径",
  authority_protected_path_touched: "触碰受保护路径",
  automation_action: "自动操作",
  automation_observation: "自动观察",
  conditional_access: "条件放行",
  deferred_access: "延后放行",
  goal_control: "目标管理",
  host_command_executed: "执行主机命令",
  human_sovereignty_override: "机主越级处置",
  kernel_implementation: "内核实现变更",
  kernel_status: "内核状态检查",
  login_throttled: "登录限流",
  permission_check: "权限核查",
  phase_gate: "阶段门禁",
  plugin_lifecycle: "插件启停",
  policy_eval: "策略评估",
  role_grant: "授予角色",
  role_revoke: "收回角色",
  state_change: "状态变更",
};

function humanEventNames(codes: string[]): string[] {
  const names: string[] = [];
  for (const code of codes) {
    const name = EVENT_TYPE_LABELS[code] ?? "其他操作";
    if (!names.includes(name)) names.push(name);
    if (names.length >= 10) break;
  }
  return names;
}

const BLOCKED_OUTCOMES = new Set(["deny", "denied", "blocked", "failure"]);

function build(params: Obj): Record<string, unknown> {
  const err = (error: string) => ({
    outputs: 0,
    tokens_used: "0",
    worked_bot_codes: [] as number[],
    jobs_done: [] as string[],
    blocked_or_tripped: [] as string[],
    done_human: [] as string[],
    blocked_human: [] as string[],
    error,
  });
  const rows = Array.isArray(params.rows) ? params.rows : [];
  let tokens = 0n;
  let outputs = 0;
  const botRank = new Map<number, number>();
  for (const raw of rows) {
    const row = asObj(raw);
    if (row.is_target !== true) continue;
    outputs += 1;
    const total = asFact(row.total);
    if (total.truthy) {
      const value = pyIntOrZero(total);
      if (typeof value === "string") return err(value);
      tokens += value;
    } else {
      const tin = pyIntOrZero(asFact(row.tokens_in));
      if (typeof tin === "string") return err(tin);
      const tout = pyIntOrZero(asFact(row.tokens_out));
      if (typeof tout === "string") return err(tout);
      tokens += tin + tout;
    }
    if (row.actor_truthy === true &&
        typeof row.actor_code === "number") {
      const rank = typeof row.actor_rank === "number"
        ? row.actor_rank : row.actor_code;
      if (!botRank.has(row.actor_code)) botRank.set(row.actor_code, rank);
    }
  }
  const workedBotCodes = [...botRank.entries()]
    .sort((a, b) => a[1] - b[1] || a[0] - b[0])
    .map(([code]) => code);
  const blocked: string[] = [];
  if (Array.isArray(params.blocked_initial)) {
    for (const label of params.blocked_initial) {
      if (typeof label === "string") blocked.push(label);
    }
  }
  const done: string[] = [];
  const events = Array.isArray(params.events) ? params.events : [];
  for (const raw of events) {
    const event = asObj(raw);
    if (event.is_target !== true) continue;
    const label = typeof event.event_type === "string"
      ? event.event_type : "";
    if (label === "state_change") continue;
    const outcome = typeof event.outcome === "string" ? event.outcome : "";
    if (BLOCKED_OUTCOMES.has(outcome)) {
      blocked.push(label);
    } else if (label && !done.includes(label)) {
      done.push(label);
    }
  }
  // Python sorted(set(...)): code-point order. JS default
  // string sort is UTF-16 code-unit order, which differs
  // only across the BMP boundary; compare code points.
  const blockedSorted = [...new Set(blocked)].sort((a, b) => {
    const ai = Array.from(a);
    const bi = Array.from(b);
    const n = Math.min(ai.length, bi.length);
    for (let i = 0; i < n; i += 1) {
      const d = (ai[i].codePointAt(0) ?? 0) - (bi[i].codePointAt(0) ?? 0);
      if (d !== 0) return d;
    }
    return ai.length - bi.length;
  });
  return {
    outputs,
    tokens_used: tokens.toString(),
    worked_bot_codes: workedBotCodes,
    jobs_done: done,
    blocked_or_tripped: blockedSorted,
    done_human: humanEventNames(done),
    blocked_human: humanEventNames(blockedSorted),
    error: null,
  };
}

export interface DailySummaryRequest {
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

export function dispatchDailySummary(
  request: DailySummaryRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.daily_summary_space_id);
  switch (request.method) {
    case "build":
      return build(params);
    default:
      return fail(
        "unknown_method",
        `unknown daily summary method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as DailySummaryRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchDailySummary(request),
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
