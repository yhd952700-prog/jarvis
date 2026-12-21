// Document limits judgement core: the limit and
// structure validation of document generation
// (title empty/200 chars, paragraphs 200/5000, table
// 500 rows/32 cols/5000-char cells, sheets 1..20,
// sheet name 31 chars and bad-char set with the
// SheetN default plan and duplicate refusal, per
// sheet 5000 rows/64 cols/5000-char text cells with
// number/boolean/null passthrough, slides 100,
// per-slide title gate, bullets 50/5000) plus the
// validation-versus-engine-check ordering (pdf: all
// validation then engine; xlsx: sheet count, engine,
// then per sheet; pptx: title and slide count,
// engine, then per slide) as a deterministic unit
// plan. This core stores nothing and reads nothing
// -- Python keeps the document text as single truth
// and passes typed facts only: stripped lengths,
// counts, cell kinds reduced to lengths, a bad-char
// boolean, opaque sheet-name codes, and extraction
// error markers. Title, paragraph, table, sheet
// name and bullet text never cross IPC; Python
// refills them locally. reportlab / openpyxl /
// python-pptx generation (the mature libraries) and
// str() conversion extraction stay Python.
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
// in src/documents/generate.py): the rules are
// JARVIS's own judgement, moved here verbatim so
// document limits have ONE authority; the Python
// copy is deleted. Quirks preserved: an empty
// stripped sheet name plans the SheetN default
// before the length/bad-char gate; duplicate sheet
// names are refused after the name gate; a text
// cell over the limit before a str() conversion
// error in the same row wins over that error, and
// the conversion error itself is replayed locally
// by Python; row column count is judged before
// that row's cells, rows in order. Sidecar
// unavailable fails closed in Python: no document
// is fabricated.
//
// Space guard layer + JSON dispatch are the JARVIS
// seam: document generation has no Space of its
// own and travels under the global_legacy envelope
// (the gateway owns account/Space isolation); a
// payload claiming a Space must claim the envelope
// Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class DocumentLimitsCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;

  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "DocumentLimitsCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new DocumentLimitsCoreError(reason, message, params);
}

type Obj = Record<string, unknown>;

function asObj(value: unknown): Obj {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? (value as Obj)
    : {};
}

function num(value: unknown): number {
  return typeof value === "number" && Number.isFinite(value) ? value : 0;
}

const MAX_TITLE_CHARS = 200;
const MAX_PARAGRAPHS = 200;
const MAX_PARAGRAPH_CHARS = 5000;
const MAX_TABLE_ROWS = 500;
const MAX_TABLE_COLS = 32;
const MAX_SHEETS = 20;
const MAX_SHEET_NAME_CHARS = 31;
const MAX_SHEET_ROWS = 5000;
const MAX_SHEET_COLS = 64;
const MAX_CELL_CHARS = 5000;
const MAX_SLIDES = 100;
const MAX_BULLETS = 50;

function titleGate(titleLen: number): void {
  if (titleLen === 0) fail("title_empty", "document title is empty");
  if (titleLen > MAX_TITLE_CHARS) {
    fail("title_too_long", "document title too long");
  }
}

function extraction(stage: string, sheet = -1, row = -1): never {
  return fail(
    "extraction_error",
    `extraction failed (stage=${stage}) (sheet ${sheet}) (row ${row})`,
    { stage, sheet, row },
  );
}

function pdf(params: Obj): Record<string, unknown> {
  if (params.title_error === true) extraction("title");
  titleGate(num(params.title_len));
  if (params.para_error === true) extraction("paragraphs");
  if (num(params.para_count) > MAX_PARAGRAPHS) {
    fail("paragraphs_too_many", "too many paragraphs");
  }
  if (num(params.para_max_len) > MAX_PARAGRAPH_CHARS) {
    fail("paragraph_too_long", "paragraph too long");
  }
  if (params.table_error === true) extraction("table");
  const rows = Array.isArray(params.table_rows) ? params.table_rows : [];
  if (rows.length > MAX_TABLE_ROWS) {
    fail("table_rows_too_many", "too many table rows");
  }
  for (const raw of rows) {
    const row = asObj(raw);
    if (num(row.cols) > MAX_TABLE_COLS) {
      fail("table_cols_too_many", "too many table columns");
    }
    if (num(row.max_cell_len) > MAX_CELL_CHARS) {
      fail("table_cell_too_long", "table cell too long");
    }
  }
  return { ok: true };
}

function xlsxCount(params: Obj): Record<string, unknown> {
  const count = num(params.count);
  if (count === 0) fail("sheets_empty", "at least one sheet is required");
  if (count > MAX_SHEETS) fail("sheets_too_many", "too many sheets");
  return { ok: true };
}

function xlsxSheets(params: Obj): Record<string, unknown> {
  const sheets = Array.isArray(params.sheets) ? params.sheets : [];
  const seen: unknown[] = [];
  const namePlans: Record<string, unknown>[] = [];
  for (let index = 0; index < sheets.length; index += 1) {
    const sheet = asObj(sheets[index]);
    if (sheet.is_dict !== true) {
      fail("sheet_not_object", "sheet must be an object");
    }
    if (sheet.name_error === true) extraction("name", index);
    const useDefault = num(sheet.name_len) === 0;
    if (!useDefault) {
      if (
        num(sheet.name_len) > MAX_SHEET_NAME_CHARS ||
        sheet.name_bad_char === true
      ) {
        fail(
          "sheet_name_invalid",
          `sheet name is invalid (use_default=false) (sheet ${index})`,
          { use_default: false, sheet: index },
        );
      }
    }
    const finalCode = useDefault ? sheet.code_default : sheet.code_stripped;
    if (seen.includes(finalCode)) {
      fail(
        "sheet_name_duplicate",
        `sheet name is duplicated (use_default=${useDefault}) (sheet ${index})`,
        { use_default: useDefault, sheet: index },
      );
    }
    seen.push(finalCode);
    namePlans.push({ use_default: useDefault, final_code: finalCode });
    if (sheet.rows_error === true) extraction("rows", index);
    if (num(sheet.rows_count) > MAX_SHEET_ROWS) {
      fail("sheet_rows_too_many", "too many sheet rows");
    }
    const rows = Array.isArray(sheet.rows) ? sheet.rows : [];
    for (let r = 0; r < rows.length; r += 1) {
      const row = asObj(rows[r]);
      if (row.row_error === true) extraction("row", index, r);
      if (num(row.cols) > MAX_SHEET_COLS) {
        fail("sheet_cols_too_many", "too many sheet columns");
      }
      if (num(row.pre_error_max_len) > MAX_CELL_CHARS) {
        fail("sheet_cell_too_long", "sheet cell too long");
      }
      if (row.has_error === true) extraction("cell", index, r);
    }
  }
  return { ok: true, name_plans: namePlans };
}

function pptxHead(params: Obj): Record<string, unknown> {
  if (params.title_error === true) extraction("title");
  titleGate(num(params.title_len));
  if (params.slides_error === true) extraction("slides");
  if (num(params.slides_count) > MAX_SLIDES) {
    fail("slides_too_many", "too many slides");
  }
  return { ok: true };
}

function pptxSlides(params: Obj): Record<string, unknown> {
  const slides = Array.isArray(params.slides) ? params.slides : [];
  for (let index = 0; index < slides.length; index += 1) {
    const slide = asObj(slides[index]);
    if (slide.is_dict !== true) {
      fail("slide_not_object", "slide must be an object");
    }
    if (slide.title_error === true) extraction("slide_title", index);
    titleGate(num(slide.title_len));
    if (slide.bullets_error === true) extraction("bullets", index);
    if (num(slide.bullet_count) > MAX_BULLETS) {
      fail("bullets_too_many", "too many bullets");
    }
    if (num(slide.bullet_max_len) > MAX_PARAGRAPH_CHARS) {
      fail("bullet_too_long", "bullet too long");
    }
  }
  return { ok: true };
}

export interface DocumentLimitsRequest {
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

export function dispatchDocumentLimits(
  request: DocumentLimitsRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.document_limits_space_id);
  switch (request.method) {
    case "pdf":
      return pdf(params);
    case "xlsx_count":
      return xlsxCount(params);
    case "xlsx_sheets":
      return xlsxSheets(params);
    case "pptx_head":
      return pptxHead(params);
    case "pptx_slides":
      return pptxSlides(params);
    default:
      return fail(
        "unknown_method",
        `unknown document limits method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as DocumentLimitsRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchDocumentLimits(request),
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
