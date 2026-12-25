// Intel weekly report judgement core: the
// deterministic rendering verdicts behind
// src/intel/report.py (candidate status
// counts and label/fallback selection,
// licence allowed display, advisory
// ecosystem/package and queried-empty
// branches, version-change fallback chains,
// capability-gap relevance filtering and
// four-state labels, adoptable/rejected
// partitioning, unfetched three-source
// de-duplication order, provenance history
// branches, empty-section branches and the
// report stamp truncation). The former
// Python judgement is deleted; this core is
// the ONE authority. It stores nothing and
// reads nothing -- Python probes only
// (attribute truthiness, status equality
// codes, dict access, equality tokens for
// de-duplication keys) and extracts typed
// facts. Repo urls, names, urls and report
// text never cross IPC; the Python adapter
// refills the exact old values locally per
// this verdict. File writing and clocks are
// NOT here: they stay Python. A core outage
// fails closed: no verdict is fabricated.
//
// Provenance: validator judgement form after
// Paperclip (MIT, commit
// 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
// packages/shared/src/validators/*;
// packages/shared package.json license=MIT,
// root LICENSE MIT; no enterprise/ee/AGPL/
// BSL/SSPL paths), upstream not checked out
// or copied; see sidecar/NOTICE.md and
// compliance/DUAL-ENGINE-SBOM.json.
//
// JARVIS adaptations, registered not hidden:
// Python probe execution stays Python
// (truthiness, equality and dict probes are
// not reimplemented here); only typed facts
// (booleans, status codes, opaque equality
// tokens) enter IPC. Narrowing registered:
// records are the intel dataclasses with
// plain str/bool/list/dict fields and the
// collections are list/tuple sequences; no
// production caller passes arbitrary evil
// objects. Quirks preserved: an unknown
// candidate/advisory/gap status renders the
// raw status text, a fetched advisory with
// no advisory id renders the queried-empty
// note instead of its status label, gaps
// render only relevant rows but the empty
// note keys on relevant emptiness inside a
// non-empty gap list, unfetched entries
// de-duplicate across candidates, snapshot
// details and advisories by the exact
// (repo, kind, url) key in that source
// order, and the history first-capture
// branch wins over the changed branch.
// Unknown methods and malformed facts are
// refused, never faked.
//
// Space guard layer + JSON dispatch are the
// JARVIS seam: the intel report is not
// bound to a Space, so calls travel under
// the global_legacy envelope; a payload
// claiming a Space must claim the envelope
// Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class IntelReportCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "IntelReportCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new IntelReportCoreError(reason, message, params);
}

type Verdict = Record<string, unknown>;
type Obj = Record<string, unknown>;

function asObj(value: unknown): Obj {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Obj)
    : {};
}

function badFacts(fact: string): never {
  return fail(
    "bad_facts",
    `intel report fact ${fact} is not valid`);
}

function boolFact(obj: Obj, name: string): boolean {
  const value = obj[name];
  if (typeof value !== "boolean") return badFacts(name);
  return value;
}

function intFact(
  obj: Obj, name: string, min: number, max: number,
): number {
  const value = obj[name];
  if (
    typeof value !== "number" || !Number.isInteger(value)
    || value < min || value > max
  ) {
    return badFacts(name);
  }
  return value;
}

function tokenFact(obj: Obj, name: string): number {
  return intFact(obj, name, 0, 1000000000);
}

function objArray(params: Obj, name: string): Obj[] {
  const value = params[name];
  if (!Array.isArray(value)) return badFacts(name);
  for (const item of value) {
    if (!item || typeof item !== "object" || Array.isArray(item)) {
      return badFacts(name);
    }
  }
  return value as Obj[];
}

function fallbackChoice(
  first: boolean, second: boolean,
): number {
  return first ? 0 : second ? 1 : 2;
}

function render(params: Obj): Verdict {
  const quotaNotes = intFact(
    params, "quota_notes_count", 0, 1000000);
  const capabilityCustom = boolFact(params, "capability_custom");
  const candidates = objArray(params, "candidates");
  const licenses = objArray(params, "licenses");
  const advisories = objArray(params, "advisories");
  const changes = objArray(params, "changes");
  const gaps = objArray(params, "gaps");
  const proposals = objArray(params, "proposals");
  const snapshots = objArray(params, "snapshots");
  const provenance = objArray(params, "provenance");

  let fetched = 0;
  let partial = 0;
  let unfetchedCount = 0;
  const candidateRows = candidates.map((row) => {
    const status = intFact(row, "status", 0, 3);
    if (status === 0) fetched += 1;
    if (status === 1) partial += 1;
    if (status === 2) unfetchedCount += 1;
    tokenFact(row, "repo_token");
    return {
      label: status,
      lang_dash: !boolFact(row, "lang"),
      stars_dash: boolFact(row, "stars_none"),
      commit_dash: !boolFact(row, "commit"),
      error_suffix: boolFact(row, "error"),
    };
  });
  const licenseRows = licenses.map((row) => ({
    allowed_code: boolFact(row, "allowed") ? 0 : 1,
  }));
  const advisoryRows = advisories.map((row) => {
    const status = intFact(row, "status", 0, 3);
    const advisory = boolFact(row, "advisory");
    tokenFact(row, "repo_token");
    tokenFact(row, "source_token");
    boolFact(row, "error");
    return {
      eco_pkg_dash: !(boolFact(row, "eco")
        && boolFact(row, "pkg")),
      advisory_dash: !advisory,
      affected_dash: !boolFact(row, "affected"),
      severity_dash: !boolFact(row, "severity"),
      status_kind: status === 0 && !advisory ? 0 : 1,
      label: status,
      error_note: fallbackChoice(
        boolFact(row, "error"), boolFact(row, "note")),
    };
  });
  const changeRows = changes.map((row) => ({
    prev: fallbackChoice(
      boolFact(row, "pv"), boolFact(row, "pc")),
    curr: fallbackChoice(
      boolFact(row, "cv"), boolFact(row, "cc")),
  }));
  const relevant: number[] = [];
  const gapRows = gaps.map((row, index) => {
    if (boolFact(row, "relevant")) relevant.push(index);
    return {
      label: intFact(row, "status", 0, 4),
      files_dash: !boolFact(row, "files"),
    };
  });
  const adoptable: number[] = [];
  const rejected: number[] = [];
  proposals.forEach((row, index) => {
    if (boolFact(row, "adoptable")) {
      adoptable.push(index);
    } else {
      rejected.push(index);
    }
  });

  const seen = new Set<string>();
  const unfetched: Verdict[] = [];
  candidates.forEach((row, index) => {
    if (intFact(row, "status", 0, 3) !== 2) return;
    const repo = tokenFact(row, "repo_token");
    const key = `${repo}|${tokenFact(params, "repo_kind_token")}|${repo}`;
    if (seen.has(key)) return;
    seen.add(key);
    unfetched.push({
      kind: 0, index, detail: -1,
      fallback: !boolFact(row, "error"),
    });
  });
  snapshots.forEach((row, index) => {
    const repo = tokenFact(row, "repo_token");
    const details = objArray(row, "details");
    details.forEach((detail, detailIndex) => {
      if (boolFact(detail, "fetched")) return;
      const key = `${repo}|${tokenFact(detail, "resource_token")}`
        + `|${tokenFact(detail, "url_token")}`;
      if (seen.has(key)) return;
      seen.add(key);
      unfetched.push({
        kind: 1, index, detail: detailIndex,
        fallback: !boolFact(detail, "reason"),
      });
    });
  });
  advisories.forEach((row, index) => {
    if (intFact(row, "status", 0, 3) === 0) return;
    const key = `${tokenFact(row, "repo_token")}`
      + `|${tokenFact(params, "advisory_kind_token")}`
      + `|${tokenFact(row, "source_token")}`;
    if (seen.has(key)) return;
    seen.add(key);
    unfetched.push({
      kind: 2, index, detail: -1,
      fallback: !boolFact(row, "error"),
    });
  });

  const provenanceRows = provenance.map((row) => {
    const history = asObj(row.history);
    if (Object.keys(history).length === 0
      && row.history !== undefined
      && (typeof row.history !== "object"
        || row.history === null
        || Array.isArray(row.history))) {
      return badFacts("history");
    }
    const empty = boolFact(history, "empty");
    const first = boolFact(history, "first");
    const changed = boolFact(history, "changed");
    return {
      version_dash: !boolFact(row, "version"),
      license_dash: !boolFact(row, "license"),
      history: empty ? 0 : first ? 1 : changed ? 2 : 3,
      prev: fallbackChoice(
        boolFact(history, "pv"), boolFact(history, "pc")),
      curr: fallbackChoice(
        boolFact(history, "cv"), boolFact(history, "cc")),
      detected_suffix: boolFact(history, "detected"),
    };
  });

  return {
    counts: [fetched, partial, unfetchedCount],
    quota_has_notes: quotaNotes > 0,
    capability_custom: capabilityCustom,
    has_candidates: candidates.length > 0,
    candidate_rows: candidateRows,
    has_licenses: licenses.length > 0,
    license_rows: licenseRows,
    has_advisories: advisories.length > 0,
    advisory_rows: advisoryRows,
    has_changes: changes.length > 0,
    change_rows: changeRows,
    gaps_has: gaps.length > 0,
    gap_rows: gapRows,
    relevant,
    relevant_empty_note: gaps.length > 0 && relevant.length === 0,
    adoptable,
    rejected,
    unfetched,
    has_provenance: provenance.length > 0,
    provenance_rows: provenanceRows,
  };
}

function stamp(params: Obj): Verdict {
  const length = intFact(params, "length", 0, 1000000);
  return { take: Math.min(15, length) };
}

function judge(method: string, params: Obj): Verdict {
  if (method === "render") return render(params);
  if (method === "stamp") return stamp(params);
  return fail(
    "unknown_method",
    `unknown intel report method: ${method}`);
}

export interface IntelReportRequest {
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

export function dispatchIntelReport(
  request: IntelReportRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.intel_report_space_id);
  return judge(String(request.method), params);
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as IntelReportRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true, result: dispatchIntelReport(request),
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
