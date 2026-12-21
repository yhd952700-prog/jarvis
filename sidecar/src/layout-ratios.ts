// Three-zone shell layout ratio judgement core: the feature-flag
// wordlist, roster-width clamp, mobile/desktop resolution (panel
// leaves the inline row first, roster collapses second, chat never
// squeezed below its floor) and the contract constants as
// deterministic verdicts. This core stores nothing and reads
// nothing -- Python keeps env reading, the HTTP surface and all
// rendering as single truth and passes typed facts only: the flag
// value as a code-point sequence, widths as decimal-string int
// facts (exact beyond the safe-integer range) with a kind tag for
// non-int inputs, and truthiness booleans. No employee/session
// state, user text or credential crosses IPC.
//
// Upstream provenance: design/contract port after Rakazo
// (Apache-2.0, commit 1cf4ae3349e602973d8212eb30edb941a26698b3)
// apps/web/src/pages/Shell.tsx, shell/chat/chat-column.tsx,
// pages/shell/resizable-side-panel.tsx (paths as registered in
// src/integrations/rakazo/SBOM-rakazo.json; upstream source was
// not checked out or copied). Directory-level licence: covered
// by the repository root LICENSE and NOTICE (Apache-2.0); no
// enterprise/ee/AGPL/BSL/SSPL paths. See sidecar/NOTICE.md and
// compliance/DUAL-ENGINE-SBOM.json.
//
// JARVIS adaptations, registered not hidden (carried over from
// the deleted Python judgement in
// src/integrations/rakazo/layout_ratios.py): the rules are
// JARVIS's own judgement, moved here verbatim so layout
// classification has ONE authority; the Python copy is deleted.
// Quirks preserved: panel_inline/panel_overlay carry the
// caller's panel_open value itself (not a bool coercion) on the
// paths where the Python judgement assigned it directly, so the
// verdict reports a state ("open" = the original value, "true"/
// "false" = literal) and the adapter shapes the original back;
// the flag defaults on and only "", "1",
// "true", "yes", "on" (Python strip/lower semantics) enable it,
// garbage disables; resolve checks the flag before validating
// any width, clamp never checks the flag; a mobile viewport or
// a collapsed roster never validates the dragged roster width;
// panel_width omitted takes the contract default while an
// explicit non-int (including null) is refused.
//
// Space guard layer + JSON dispatch are the JARVIS seam: layout
// judgement is process-global judgement over already-read facts,
// so calls travel under the global_legacy envelope bucket; the
// signed envelope Space must match the params Space (enforced in
// server.ts), and a payload claiming a Space must claim the
// envelope Space. Sidecar unavailable fails closed in Python:
// the call raises, no layout verdict is fabricated.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

const ROSTER_DEFAULT_WIDTH = 316n;
const ROSTER_MIN_WIDTH = 256n;
const ROSTER_MAX_WIDTH = 480n;
const ROSTER_COLLAPSED_WIDTH = 72n;
const PANEL_DEFAULT_WIDTH = 384n;
const CHAT_MIN_WIDTH = 320n;
const MOBILE_BREAKPOINT = 768n;

const ENABLED_ENV = "JARVIS_RAKAZO_LAYOUT_ENABLED";
const ENABLED_WORDS = new Set(["", "1", "true", "yes", "on"]);

// CPython str.strip() whitespace set (str.isspace code points).
const PYTHON_WHITESPACE = new Set([
  0x09, 0x0a, 0x0b, 0x0c, 0x0d, 0x1c, 0x1d, 0x1e, 0x1f, 0x20, 0x85,
  0xa0, 0x1680, 0x2000, 0x2001, 0x2002, 0x2003, 0x2004, 0x2005,
  0x2006, 0x2007, 0x2008, 0x2009, 0x200a, 0x2028, 0x2029, 0x202f,
  0x205f, 0x3000,
]);

export class LayoutRatiosCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;

  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "LayoutRatiosCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new LayoutRatiosCoreError(reason, message, params);
}

type Obj = Record<string, unknown>;

function asObj(value: unknown): Obj {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? (value as Obj)
    : {};
}

function asList(value: unknown): unknown[] {
  return Array.isArray(value) ? value : [];
}

// Python `(os.environ.get(ENABLED_ENV) or "").strip().lower()` in
// the enabled wordlist. Only ASCII A-Z lowers into a wordlist
// letter, so ASCII lowering after the Python strip is exact.
function flagEnabled(envFact: unknown): boolean {
  const points = asList(envFact).map((point) =>
    typeof point === "number" ? point : -1,
  );
  let start = 0;
  let end = points.length;
  while (start < end && PYTHON_WHITESPACE.has(points[start])) start += 1;
  while (end > start && PYTHON_WHITESPACE.has(points[end - 1])) end -= 1;
  let word = "";
  for (let i = start; i < end; i += 1) {
    const point = points[i];
    if (point < 0 || point > 0x10ffff) return false;
    word += String.fromCodePoint(
      point >= 0x41 && point <= 0x5a ? point + 0x20 : point,
    );
  }
  return ENABLED_WORDS.has(word);
}

// Decimal-string int fact; null when the Python value was not an
// int (bool/float/str/None/other all refuse identically).
function intFact(value: unknown): bigint | null {
  const fact = asObj(value);
  if (fact.kind !== "int" || typeof fact.value !== "string") return null;
  if (!/^-?\d+$/.test(fact.value)) return null;
  return BigInt(fact.value);
}

function clampWidth(width: bigint): bigint {
  if (width < ROSTER_MIN_WIDTH) return ROSTER_MIN_WIDTH;
  if (width > ROSTER_MAX_WIDTH) return ROSTER_MAX_WIDTH;
  return width;
}

function enabledVerdict(params: Obj): Obj {
  return { enabled: flagEnabled(params.env) };
}

function clampVerdict(params: Obj): Obj {
  const width = intFact(params.width);
  if (width === null) {
    fail(
      "invalid_roster_width",
      "roster width must be an integer number of pixels",
    );
  }
  return { width: clampWidth(width as bigint).toString() };
}

function resolveVerdict(params: Obj): Obj {
  if (!flagEnabled(params.env)) {
    fail(
      "disabled",
      `Rakazo layout port is disabled (set ${ENABLED_ENV}=1 to enable)`,
    );
  }
  const viewport = intFact(params.viewport);
  if (viewport === null) {
    fail(
      "invalid_viewport_width",
      "viewport width must be an integer number of pixels",
    );
  }
  if ((viewport as bigint) <= 0n) {
    fail("viewport_not_positive", "viewport width must be positive");
  }
  const panelFact = asObj(params.panel);
  let panel: bigint;
  if (panelFact.kind === "omitted") {
    panel = PANEL_DEFAULT_WIDTH;
  } else {
    const parsed = intFact(params.panel);
    if (parsed === null) {
      fail(
        "invalid_panel_width",
        "panel width must be an integer number of pixels",
      );
    }
    panel = parsed as bigint;
    if (panel <= 0n) {
      fail("panel_not_positive", "panel width must be positive");
    }
  }
  const view = viewport as bigint;
  const collapsed = params.roster_collapsed_truthy === true;
  const panelOpen = params.panel_open_truthy === true;

  if (view < MOBILE_BREAKPOINT) {
    const rosterBase = collapsed
      ? ROSTER_COLLAPSED_WIDTH
      : ROSTER_DEFAULT_WIDTH;
    return {
      mode: "mobile",
      roster_width: (rosterBase < view ? rosterBase : view).toString(),
      roster_overlay: true,
      panel_width: (panel < view ? panel : view).toString(),
      panel_inline_state: "false",
      panel_overlay_state: "open",
      chat_width: view.toString(),
      chat_meets_min: view >= CHAT_MIN_WIDTH,
    };
  }

  let roster: bigint;
  if (collapsed) {
    roster = ROSTER_COLLAPSED_WIDTH;
  } else if (asObj(params.roster).kind === "none") {
    roster = clampWidth(ROSTER_DEFAULT_WIDTH);
  } else {
    const dragged = intFact(params.roster);
    if (dragged === null) {
      fail(
        "invalid_roster_width",
        "roster width must be an integer number of pixels",
      );
    }
    roster = clampWidth(dragged as bigint);
  }
  let panelInline = panelOpen;
  let panelForcedFalse = false;
  let chat = view - roster - (panelInline ? panel : 0n);
  if (panelInline && chat < CHAT_MIN_WIDTH) {
    // Right panel leaves the inline row first; chat keeps its floor.
    panelInline = false;
    panelForcedFalse = true;
    chat = view - roster;
  }
  if (chat < CHAT_MIN_WIDTH && roster > ROSTER_COLLAPSED_WIDTH) {
    // Then the roster collapses before chat is squeezed.
    roster = ROSTER_COLLAPSED_WIDTH;
    chat = view - roster;
  }
  return {
    mode: "desktop",
    roster_width: roster.toString(),
    roster_overlay: false,
    panel_width: panel.toString(),
    // Python: panel_inline is panel_open itself unless the
    // overlay branch forced False; panel_overlay is
    // `panel_open and not panel_inline` (the falsy original, or
    // a literal bool when panel_open was truthy).
    panel_inline_state: panelInline === panelOpen && !panelForcedFalse
      ? "open"
      : "false",
    panel_overlay_state: !panelOpen
      ? "open"
      : panelInline
        ? "false"
        : "true",
    chat_width: chat.toString(),
    chat_meets_min: chat >= CHAT_MIN_WIDTH,
  };
}

function configVerdict(): Obj {
  return {
    roster_default_width: Number(ROSTER_DEFAULT_WIDTH),
    roster_min_width: Number(ROSTER_MIN_WIDTH),
    roster_max_width: Number(ROSTER_MAX_WIDTH),
    roster_collapsed_width: Number(ROSTER_COLLAPSED_WIDTH),
    panel_default_width: Number(PANEL_DEFAULT_WIDTH),
    chat_min_width: Number(CHAT_MIN_WIDTH),
    mobile_breakpoint: Number(MOBILE_BREAKPOINT),
  };
}

export interface LayoutRatiosRequest {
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

export function dispatchLayoutRatios(
  request: LayoutRatiosRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.layout_ratios_space_id);
  switch (request.method) {
    case "enabled":
      return enabledVerdict(params);
    case "clamp":
      return clampVerdict(params);
    case "resolve":
      return resolveVerdict(params);
    case "config":
      return configVerdict();
    default:
      return fail(
        "unknown_method",
        `unknown layout ratios method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as LayoutRatiosRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchLayoutRatios(request),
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
