import assert from "node:assert/strict";
import test from "node:test";
import { dispatchMarkdownStructure } from "./markdown-structure-judgement.ts";

function call(method: string, params: Record<string, unknown>) {
  return dispatchMarkdownStructure({
    space_id: "global_legacy", method, params,
  });
}

function text(pieces: number[], extra: Record<string, unknown> = {}) {
  return {
    kind: "text", pieces, lead_ws: false, trail_ws: false,
    has_ws: false, strip_nonempty: pieces.length > 0, children: [],
    ...extra,
  };
}

function inline(children: unknown[]) {
  return { type: "inline", level: 1, children };
}

test("first heading skips empty and nested", () => {
  const out = call("first_heading", {
    input_ok: true,
    tokens: [
      { type: "heading_open", level: 1 },
      inline([text([0])]),
      { type: "heading_open", level: 0 },
      inline([text([], { strip_nonempty: false, has_ws: true })]),
      { type: "heading_open", level: 0 },
      inline([text([1], { trail_ws: true, has_ws: true }), text([2])]),
    ],
  });
  assert.deepEqual(out, { outcome: "ok", words: [[1], [2]] });
});

test("first paragraph image-only skipped, word merge", () => {
  const image = {
    kind: "image", pieces: [], lead_ws: false, trail_ws: false,
    has_ws: false, strip_nonempty: false,
    children: [text([0])],
  };
  const out = call("first_paragraph", {
    input_ok: true,
    tokens: [
      { type: "paragraph_open", level: 0 },
      inline([image]),
      { type: "paragraph_open", level: 0 },
      inline([text([1]), text([2])]),
    ],
  });
  // No whitespace between pieces 1 and 2: one merged word.
  assert.deepEqual(out, { outcome: "ok", words: [[1, 2]] });
});

test("categorized bullet items stacks", () => {
  const item = (piece: number) => [
    { type: "list_item_open", level: 1 },
    { type: "paragraph_open", level: 2 },
    inline([text([piece])]),
    { type: "paragraph_close", level: 2 },
    { type: "list_item_close", level: 1 },
  ];
  const out = call("categorized_bullet_items", {
    input_ok: true,
    tokens: [
      { type: "heading_open", level: 0 },
      inline([text([0])]),
      { type: "bullet_list_open", level: 0 },
      ...item(1),
      { type: "ordered_list_open", level: 1 },
      ...item(2),
      { type: "ordered_list_close", level: 1 },
      { type: "bullet_list_close", level: 0 },
      { type: "blockquote_open", level: 0 },
      { type: "bullet_list_open", level: 1 },
      ...item(3),
      { type: "bullet_list_close", level: 1 },
      { type: "blockquote_close", level: 0 },
    ],
  });
  assert.deepEqual(out, {
    outcome: "ok",
    items: [{ category: [[0]], body: [[1]] }],
  });
});

test("space guard and input not ok", () => {
  assert.throws(() => dispatchMarkdownStructure({
    space_id: "global_legacy", method: "first_heading",
    params: { space_id: "other" },
  }));
  assert.deepEqual(
    call("first_heading", { input_ok: false, tokens: [] }),
    { outcome: "ok", words: [] });
});
