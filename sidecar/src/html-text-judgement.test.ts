import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import test from "node:test";

import {
  HtmlTextCoreError,
  dispatchHtmlText,
} from "./html-text-judgement.ts";

function call(params: Record<string, unknown> = {}) {
  return dispatchHtmlText({
    space_id: "global_legacy",
    method: "html_text_judgement",
    params,
  });
}

function tag(name: string): string {
  return createHash("sha256").update(name).digest("hex");
}

// Text fact: [lead, trail, tokenIds]
function text(...tokens: number[]) {
  return [false, false, tokens];
}
function node(
  name: string | null,
  textFact: unknown = null,
  tailFact: unknown = null,
  children: unknown[] = [],
) {
  return [name === null ? null : tag(name), textFact, tailFact, children];
}

const ok = {
  is_str: true,
  strip_empty: false,
  import_error: "none",
  tree: node("html", null, null, [
    node("head", null, null, [node("title", text(0))]),
    node("body", null, null, [
      node("h1", text(1)),
      node("p", text(2, 3)),
      node("ul", null, null, [node("li", text(4)), node("li", text(5))]),
    ]),
  ]),
};

test("gates in old order", () => {
  assert.deepEqual(call({ is_str: false }), { action: "error_type" });
  assert.deepEqual(call({ is_str: true, strip_error: true }), {
    action: "raise_probe",
  });
  assert.deepEqual(call({ is_str: true, strip_empty: true }), {
    action: "empty",
  });
  assert.deepEqual(
    call({ ...ok, import_error: "import" }),
    { action: "error_lxml_missing" },
  );
  assert.deepEqual(
    call({ ...ok, import_error: "other" }),
    { action: "raise_probe" },
  );
  assert.deepEqual(call({ ...ok, parser_error: true }), {
    action: "raise_probe",
  });
  assert.deepEqual(call({ ...ok, parse_error: true }), {
    action: "error_parse",
  });
  assert.deepEqual(call({ ...ok, parse_probe_error: true }), {
    action: "raise_probe",
  });
  assert.deepEqual(call({ ...ok, error_log_error: true }), {
    action: "raise_probe",
  });
  assert.deepEqual(call({ ...ok, fatal_error: true }), {
    action: "error_fatal",
  });
  assert.deepEqual(call({ ...ok, tree_error: true }), {
    action: "raise_probe",
  });
});

test("title selection and block assembly", () => {
  assert.deepEqual(call(ok), {
    action: "ok",
    title_pieces: [[0]],
    text_pieces: [
      "# ", [1], "\n\n", [2], " ", [3], "\n\n",
      "- ", [4], "\n\n", "- ", [5],
    ],
  });
});

test("svg/body title never hijacks, skip tails count", () => {
  const tree = node("html", null, null, [
    node("body", null, null, [
      node("svg", null, null, [
        node("title", text(0)),
        node("text", text(1)),
      ]),
      node("script", text(2), text(3)),
      node("p", text(4)),
    ]),
  ]);
  assert.deepEqual(call({ ...ok, tree }), {
    action: "ok",
    title_pieces: null,
    // skip tail merges into the buffer with no
    // intervening whitespace (old behaviour)
    text_pieces: [[1, 3], "\n\n", [4]],
  });
});

test("token groups merge across boundary without whitespace", () => {
  const tree = node("body", null, null, [
    node("p", text(0), null, [
      node("b", text(1), text(2)),
    ]),
    node("p", [false, true, [3]], null, [
      node("b", [true, false, [4]]),
    ]),
  ]);
  assert.deepEqual(call({ ...ok, tree }), {
    action: "ok",
    title_pieces: null,
    text_pieces: [[0, 1, 2], "\n\n", [3], " ", [4]],
  });
});

test("nested heading, li fold, table row, bare li", () => {
  const tree = node("body", null, null, [
    node("h1", text(0), null, [node("h2", text(1))]),
    node("ul", null, null, [
      node("li", null, null, [node("p", text(2))]),
      node("li"),
    ]),
    node("table", null, null, [
      node("tr", null, null, [
        node("td", text(3)),
        node("td"),
        node("th", text(4)),
      ]),
    ]),
  ]);
  assert.deepEqual(call({ ...ok, tree }), {
    action: "ok",
    title_pieces: null,
    text_pieces: [
      "# ", [0], "\n\n", "## ", [1], "\n\n",
      "- ", [2], "\n\n", "-", "\n\n",
      "| ", [3], " | ", [4], " |",
    ],
  });
});

test("space guard and unknown method refuse", () => {
  assert.throws(
    () => call({ ...ok, space_id: "other" }),
    (error: unknown) =>
      error instanceof HtmlTextCoreError &&
      error.reason === "space_mismatch",
  );
  assert.throws(
    () => call({ ...ok, html_text_space_id: "other" }),
    (error: unknown) =>
      error instanceof HtmlTextCoreError &&
      error.reason === "space_mismatch",
  );
  assert.throws(
    () =>
      dispatchHtmlText({
        space_id: "global_legacy",
        method: "nope",
        params: {},
      }),
    (error: unknown) =>
      error instanceof HtmlTextCoreError &&
      error.reason === "unknown_method",
  );
  assert.throws(
    () =>
      dispatchHtmlText({
        space_id: "",
        method: "html_text_judgement",
        params: {},
      }),
    (error: unknown) =>
      error instanceof HtmlTextCoreError &&
      error.reason === "space_missing",
  );
});
