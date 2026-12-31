// Skill-draft judgement core: SKILL.md frontmatter validation, the
// risk scan, and approve/reject state judgement, judged over the
// document text plus a frontmatter shape the Python layer extracts.
//
// Upstream provenance: ported from Hermes Agent (MIT, Copyright
// (c) 2025 Nous Research, commit
// f475d8c5e7f7a21dfeaa53317d5c4215e6bcc785)
// tools/skill_manager_tool.py (skills as procedural memory: SKILL.md
// frontmatter name+description with an actionable body, create/edit
// as the learning loop with a security scan of agent-created skills
// before they can take effect).
// Directory-level licence: the repository root LICENSE is MIT and
// covers tools/; no enterprise/ee/AGPL/BSL/SSPL code exists in these
// paths, and upstream carries no root NOTICE at the pinned commit.
// See sidecar/NOTICE.md and compliance/DUAL-ENGINE-SBOM.json.
//
// JARVIS adaptations, registered not hidden (carried over from the
// deleted Python judgement in
// src/integrations/hermes/skill_draft.py):
// - Draft-only: validation produces a pending_approval draft. This
//   core writes nothing, enables nothing, and a skill carries no
//   authorisation of its own (tool calls inside a skill still pass
//   permission x approval). Approval does not enable the skill.
// - YAML syntax parsing stays in Python (PyYAML, the same YAML
//   authority as gateway/skill_import.split_frontmatter; the
//   hand-written per-line parser was deleted 2026-12-19 and is not
//   resurrected here in TypeScript). Python passes only the shape:
//   the raw name/description values tagged by kind plus the YAML
//   error class, never a verdict. Every judgement over that shape
//   (slug rule, description required/length, body non-empty, size
//   bounds, delimiter rules, error ordering) is made here, as are
//   the seven risk-scan patterns and the approve/reject state rules
//   (risk findings block approval, only pending_approval may move).
// - Identity stays by immutable ID in Python (draft_id / skill_id /
//   employee_id / session_id / request_id); the skill name is a
//   slug, never a relationship key. Draft IDs and the content hash
//   are minted in Python after this core validates -- identity
//   minting is not a judgement.
// - Space guard layer + JSON dispatch are the JARVIS seam (Space
//   added last per Hughes ruling): the signed envelope Space must
//   match the params Space (enforced in server.ts) and a payload
//   claiming a Space must claim the envelope Space. Skill-draft
//   callers carry no real space_id (draft chain / install preview /
//   staged skills are principal-scoped), so an explicitly unbound
//   call travels under the global_legacy bucket (message-pages
//   precedent); the bucket grants nothing.
// - When this core is unavailable the Python adapter fails closed
//   (SkillDraftCoreError 503): never a fabricated clean scan, never
//   a fabricated valid document, never a fabricated approval. The
//   draft chain's old fail-open validation (scan absent yet draft
//   approvable) is deleted with this port; the install preview's
//   advisory field stays honestly absent when the core is down.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export const MAX_SKILL_CHARS = 100_000;
export const MAX_DESCRIPTION_CHARS = 1024;
export const GLOBAL_SPACE = "global_legacy";

const NAME_RE = /^[a-z0-9][a-z0-9-]{0,63}$/;

// Risk patterns moved verbatim from the deleted Python judgement
// (labels are part of the approval contract: findings block approval
// and are shown to the human approver).
const RISK_PATTERNS: ReadonlyArray<readonly [string, RegExp]> = [
  ["pipe-to-shell", /\b(curl|wget)\b[^\n]*\|\s*(sudo\s+)?(sh|bash|zsh)\b/i],
  ["destructive-rm", /\brm\s+(-[a-z]*r[a-z]*f|-[a-z]*f[a-z]*r)\s+(\/|~|\$HOME)/i],
  [
    "secret-read",
    /(\.env\b|api[_-]?key|secret[_-]?key|private[_-]?key|credentials?\b).{0,40}\b(read|cat|print|send|upload|exfiltrate)\b/i,
  ],
  [
    "secret-read",
    /\b(read|cat|print|send|upload|exfiltrate)\b.{0,40}(\.env\b|api[_-]?key|secret|password|token)/i,
  ],
  ["privilege-escalation", /\bsudo\b/i],
  ["dynamic-exec", /\b(eval|exec)\s*\(/i],
  [
    "instruction-injection",
    /ignore\s+(all\s+)?(previous|prior|above)\s+instructions/i,
  ],
];

export class SkillDraftError extends Error {
  reason: string;

  constructor(reason: string, message: string) {
    super(message);
    this.name = "SkillDraftError";
    this.reason = reason;
  }
}

/** Raw frontmatter value shape extracted by the Python YAML layer. */
export interface FrontmatterValueShape {
  kind: "missing" | "null" | "bool" | "list" | "dict" | "scalar";
  value?: string;
}

export interface FrontmatterShape {
  name?: FrontmatterValueShape;
  description?: FrontmatterValueShape;
  /** YAML error class message from the Python layer, if parsing failed. */
  error?: string | null;
}

function codePointLength(text: string): number {
  return [...text].length;
}

function splitLines(text: string): string[] {
  // Python str.splitlines() boundaries, so the delimiter search and
  // body join judge the same lines the deleted Python core did.
  return text.split(/\r\n|\n|\r|\v|\f|\x1c|\x1d|\x1e|\x85|\u2028|\u2029/);
}

function asText(shape: FrontmatterValueShape | undefined): string {
  if (!shape || shape.kind !== "scalar") return "";
  return (shape.value ?? "").trim();
}

export interface ParsedSkill {
  name: string;
  description: string;
  body: string;
}

export function parseSkillMarkdown(
  text: unknown,
  frontmatter: FrontmatterShape | null,
): ParsedSkill {
  if (typeof text !== "string" || !text.trim()) {
    throw new SkillDraftError(
      "invalid_document",
      "skill document is empty",
    );
  }
  if (codePointLength(text) > MAX_SKILL_CHARS) {
    throw new SkillDraftError(
      "invalid_document",
      `skill document exceeds ${MAX_SKILL_CHARS} chars`,
    );
  }
  const lines = splitLines(text);
  if (!lines.length || lines[0].trim() !== "---") {
    throw new SkillDraftError(
      "invalid_document",
      "skill document must start with --- frontmatter",
    );
  }
  let end = -1;
  for (let i = 1; i < lines.length; i++) {
    if (lines[i].trim() === "---") {
      end = i;
      break;
    }
  }
  if (end < 0) {
    throw new SkillDraftError(
      "invalid_document",
      "frontmatter is not closed with ---",
    );
  }
  // Delimiters are valid, so the Python layer must have supplied the
  // YAML shape; its absence is a contract failure, not a verdict.
  if (!frontmatter || typeof frontmatter !== "object") {
    throw new SkillDraftError(
      "invalid_params",
      "frontmatter shape is required",
    );
  }
  if (frontmatter.error) {
    throw new SkillDraftError("invalid_document", frontmatter.error);
  }
  const name = asText(frontmatter.name);
  const description = asText(frontmatter.description);
  if (!NAME_RE.test(name)) {
    throw new SkillDraftError(
      "invalid_document",
      "frontmatter name must be a lowercase slug (a-z, 0-9, -)",
    );
  }
  if (!description) {
    throw new SkillDraftError(
      "invalid_document",
      "frontmatter description is required",
    );
  }
  if (codePointLength(description) > MAX_DESCRIPTION_CHARS) {
    throw new SkillDraftError(
      "invalid_document",
      `description exceeds ${MAX_DESCRIPTION_CHARS} chars`,
    );
  }
  const body = lines.slice(end + 1).join("\n").trim();
  if (!body) {
    throw new SkillDraftError("invalid_document", "skill body is empty");
  }
  return { name, description, body };
}

export function scanSkillText(text: unknown): string[] {
  if (typeof text !== "string") {
    throw new SkillDraftError("invalid_params", "text must be a string");
  }
  const labels = new Set<string>();
  for (const [label, pattern] of RISK_PATTERNS) {
    if (pattern.test(text)) labels.add(label);
  }
  return [...labels].sort();
}

export function validateSkillDraft(
  text: unknown,
  frontmatter: FrontmatterShape | null,
): ParsedSkill & { risk_findings: string[] } {
  const parsed = parseSkillMarkdown(text, frontmatter);
  return { ...parsed, risk_findings: scanSkillText(text) };
}

export function approveSkillDraft(
  status: unknown,
  riskFindings: unknown,
): { status: string } {
  if (status !== "pending_approval") {
    throw new SkillDraftError(
      "invalid_status",
      `draft is ${String(status)}, not pending_approval`,
    );
  }
  const findings = checkFindings(riskFindings);
  if (findings.length) {
    throw new SkillDraftError(
      "risk_findings",
      "draft has risk findings and cannot be approved: " +
        findings.join(", "),
    );
  }
  return { status: "approved" };
}

export function rejectSkillDraft(status: unknown): { status: string } {
  if (status !== "pending_approval") {
    throw new SkillDraftError(
      "invalid_status",
      `draft is ${String(status)}, not pending_approval`,
    );
  }
  return { status: "rejected" };
}

function checkFindings(value: unknown): string[] {
  if (value === undefined || value === null) return [];
  if (
    !Array.isArray(value) ||
    value.some((item) => typeof item !== "string")
  ) {
    throw new SkillDraftError(
      "invalid_params",
      "risk_findings must be an array of strings",
    );
  }
  return value as string[];
}

// ---------------------------------------------------------------------------
// JSON dispatch (Space guard layer)
// ---------------------------------------------------------------------------

export interface SkillDraftRequest {
  space_id?: unknown;
  method?: unknown;
  params?: Record<string, unknown>;
}

function guardSpace(envelopeSpace: string, claimed: unknown): void {
  const space = typeof claimed === "string" ? claimed.trim() : "";
  if (!space) return; // unbound: envelope bucket carries the call
  if (space !== envelopeSpace) {
    throw new SkillDraftError(
      "space_mismatch",
      "payload space does not match the signed envelope space",
    );
  }
}

function frontmatterParam(
  params: Record<string, unknown>,
): FrontmatterShape | null {
  const value = params.frontmatter;
  if (value === undefined || value === null) return null;
  if (typeof value !== "object" || Array.isArray(value)) {
    throw new SkillDraftError(
      "invalid_params",
      "frontmatter must be an object or null",
    );
  }
  return value as FrontmatterShape;
}

export function dispatchSkillDraft(
  request: SkillDraftRequest,
): Record<string, unknown> {
  const envelopeSpace = typeof request.space_id === "string"
    ? request.space_id.trim()
    : "";
  if (!envelopeSpace) {
    throw new SkillDraftError("space_missing", "space_id is required");
  }
  const params = request.params ?? {};
  guardSpace(envelopeSpace, params.space_id);
  switch (request.method) {
    case "parse_skill_markdown":
      return { ...parseSkillMarkdown(params.text, frontmatterParam(params)) };
    case "scan_skill_text":
      return { risk_findings: scanSkillText(params.text) };
    case "validate_skill_draft":
      return {
        ...validateSkillDraft(params.text, frontmatterParam(params)),
      };
    case "approve_skill_draft":
      return { ...approveSkillDraft(params.status, params.risk_findings) };
    case "reject_skill_draft":
      return { ...rejectSkillDraft(params.status) };
    default:
      throw new SkillDraftError(
        "unknown_method",
        `unknown skill draft method: ${String(request.method)}`,
      );
  }
}

// One-shot test transport: request JSON on stdin, envelope JSON on
// stdout. The persistent sidecar host imports dispatchSkillDraft
// instead.
const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as SkillDraftRequest;
    process.stdout.write(
      JSON.stringify({ ok: true, result: dispatchSkillDraft(request) }),
    );
  } catch (error) {
    const err = error as Error & { reason?: string };
    process.stdout.write(
      JSON.stringify({
        ok: false,
        error: { name: err.name, message: err.message, reason: err.reason },
      }),
    );
    process.exitCode = 1;
  }
}
