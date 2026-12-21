import assert from "node:assert/strict";
import test from "node:test";
import { dispatchDocumentLimits } from "./document-limits.ts";

function call(
  method: string,
  params: Record<string, unknown>,
  space = "global_legacy",
) {
  return dispatchDocumentLimits({
    space_id: space,
    method,
    params,
  }) as Record<string, unknown>;
}

function reason(method: string, params: Record<string, unknown>): string {
  try {
    call(method, params);
  } catch (error) {
    return (error as { reason: string }).reason;
  }
  throw new Error("expected refusal");
}

const pdfOk = {
  title_error: false,
  title_len: 5,
  para_error: false,
  para_count: 1,
  para_max_len: 3,
  table_error: false,
  table_rows: [{ cols: 2, max_cell_len: 3 }],
};

test("pdf limits and stage order", () => {
  assert.deepEqual(call("pdf", pdfOk), { ok: true });
  assert.equal(reason("pdf", { ...pdfOk, title_len: 0 }), "title_empty");
  assert.equal(
    reason("pdf", { ...pdfOk, title_len: 201 }),
    "title_too_long",
  );
  // Title gate beats paragraph extraction error (legacy order).
  assert.equal(
    reason("pdf", { ...pdfOk, title_len: 0, para_error: true }),
    "title_empty",
  );
  assert.equal(
    reason("pdf", { ...pdfOk, para_error: true }),
    "extraction_error",
  );
  assert.equal(
    reason("pdf", { ...pdfOk, para_count: 201, para_max_len: 9999 }),
    "paragraphs_too_many",
  );
  assert.equal(
    reason("pdf", { ...pdfOk, para_max_len: 5001 }),
    "paragraph_too_long",
  );
  // Row order: row 0 cell violation beats row 1 column violation.
  assert.equal(
    reason("pdf", {
      ...pdfOk,
      table_rows: [
        { cols: 2, max_cell_len: 5001 },
        { cols: 33, max_cell_len: 1 },
      ],
    }),
    "table_cell_too_long",
  );
  assert.equal(
    reason("pdf", {
      ...pdfOk,
      table_rows: [{ cols: 33, max_cell_len: 5001 }],
    }),
    "table_cols_too_many",
  );
  assert.equal(
    reason("pdf", {
      ...pdfOk,
      table_rows: Array.from({ length: 501 }, () => ({
        cols: 1,
        max_cell_len: 1,
      })),
    }),
    "table_rows_too_many",
  );
});

const sheetOk = {
  is_dict: true,
  name_error: false,
  name_len: 3,
  name_bad_char: false,
  code_stripped: 7,
  code_default: 9,
  rows_error: false,
  rows_count: 1,
  rows: [{ cols: 2, pre_error_max_len: 3, has_error: false }],
};

test("xlsx count, sheet name plan, duplicate, rows", () => {
  assert.equal(reason("xlsx_count", { count: 0 }), "sheets_empty");
  assert.equal(reason("xlsx_count", { count: 21 }), "sheets_too_many");
  const verdict = call("xlsx_sheets", {
    sheets: [{ ...sheetOk, name_len: 0 }],
  });
  assert.deepEqual(verdict.name_plans, [
    { use_default: true, final_code: 9 },
  ]);
  assert.equal(
    reason("xlsx_sheets", { sheets: [{ ...sheetOk, is_dict: false }] }),
    "sheet_not_object",
  );
  assert.equal(
    reason("xlsx_sheets", {
      sheets: [{ ...sheetOk, name_bad_char: true }, sheetOk],
    }),
    "sheet_name_invalid",
  );
  assert.equal(
    reason("xlsx_sheets", { sheets: [sheetOk, sheetOk] }),
    "sheet_name_duplicate",
  );
  assert.equal(
    reason("xlsx_sheets", {
      sheets: [{ ...sheetOk, rows_count: 5001 }],
    }),
    "sheet_rows_too_many",
  );
  assert.equal(
    reason("xlsx_sheets", {
      sheets: [
        {
          ...sheetOk,
          rows: [{ cols: 65, pre_error_max_len: 0, has_error: false }],
        },
      ],
    }),
    "sheet_cols_too_many",
  );
  // Too-long text before a conversion error wins; error alone replays.
  assert.equal(
    reason("xlsx_sheets", {
      sheets: [
        {
          ...sheetOk,
          rows: [{ cols: 2, pre_error_max_len: 5001, has_error: true }],
        },
      ],
    }),
    "sheet_cell_too_long",
  );
  assert.equal(
    reason("xlsx_sheets", {
      sheets: [
        {
          ...sheetOk,
          rows: [{ cols: 2, pre_error_max_len: 3, has_error: true }],
        },
      ],
    }),
    "extraction_error",
  );
  assert.equal(
    reason("xlsx_sheets", {
      sheets: [{ ...sheetOk, rows: [{ row_error: true }] }],
    }),
    "extraction_error",
  );
});

test("pptx head and slide limits", () => {
  assert.equal(
    reason("pptx_head", {
      title_error: false,
      title_len: 0,
      slides_error: true,
      slides_count: 0,
    }),
    "title_empty",
  );
  assert.equal(
    reason("pptx_head", {
      title_error: false,
      title_len: 3,
      slides_error: false,
      slides_count: 101,
    }),
    "slides_too_many",
  );
  const slide = {
    is_dict: true,
    title_error: false,
    title_len: 3,
    bullets_error: false,
    bullet_count: 2,
    bullet_max_len: 3,
  };
  assert.deepEqual(call("pptx_slides", { slides: [slide] }), { ok: true });
  assert.equal(
    reason("pptx_slides", { slides: [{ ...slide, is_dict: false }] }),
    "slide_not_object",
  );
  assert.equal(
    reason("pptx_slides", { slides: [{ ...slide, title_len: 201 }] }),
    "title_too_long",
  );
  assert.equal(
    reason("pptx_slides", {
      slides: [{ ...slide, bullet_count: 51, bullet_max_len: 9999 }],
    }),
    "bullets_too_many",
  );
  assert.equal(
    reason("pptx_slides", {
      slides: [{ ...slide, bullet_max_len: 5001 }],
    }),
    "bullet_too_long",
  );
});

test("space guard refuses cross-space payload claim", () => {
  assert.throws(
    () => call("pdf", { ...pdfOk, space_id: "other" }),
    /space/i,
  );
  assert.throws(() => call("nope", {}), /unknown/i);
});
