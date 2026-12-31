import assert from "node:assert/strict";
import test from "node:test";

import {
  KnowledgeFiletypeCoreError,
  dispatchKnowledgeFiletype,
} from "./knowledge-filetype-judgement.ts";

function call(params: Record<string, unknown> = {}) {
  return dispatchKnowledgeFiletype({
    space_id: "global_legacy",
    method: "knowledge_filetype_judgement",
    params,
  });
}

test("classify: delegated suffixes with mime", () => {
  assert.equal(call({ phase: "classify", suffix: ".pdf" }).action, "delegated");
  assert.equal(
    call({ phase: "classify", suffix: ".pdf" }).mime,
    "application/pdf",
  );
  assert.equal(call({ phase: "classify", suffix: ".md" }).mime, "text/markdown");
  assert.equal(call({ phase: "classify", suffix: ".htm" }).action, "delegated");
  assert.equal(call({ phase: "classify", suffix: ".msg" }).action, "delegated");
});

test("classify: image suffixes incl gif", () => {
  for (const suffix of [".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp"]) {
    assert.equal(call({ phase: "classify", suffix }).action, "image", suffix);
  }
  assert.equal(call({ phase: "classify", suffix: ".gif" }).mime, "image/gif");
});

test("classify: unsupported and empty suffix fall back", () => {
  const verdict = call({ phase: "classify", suffix: ".exe" });
  assert.equal(verdict.action, "unsupported");
  assert.equal(verdict.mime, "application/octet-stream");
  assert.equal(call({ phase: "classify", suffix: "" }).action, "unsupported");
  // Lower-casing is the Python probe; exact match here.
  assert.equal(call({ phase: "classify", suffix: ".PDF" }).action, "unsupported");
});

test("supported: sorted suffix and type lists", () => {
  const verdict = call({ phase: "supported" });
  const supported = verdict.supported as string[];
  assert.equal(supported.length, 20);
  assert.deepEqual(supported, [...supported].sort());
  assert.ok(supported.includes(".gif"));
  const types = verdict.supported_types as string[];
  assert.equal(types.length, 20);
  assert.ok(types.includes("pdf"));
  assert.ok(!types.some((item) => item.startsWith(".")));
});

test("space guard and bad phase/method refuse", () => {
  assert.throws(
    () =>
      dispatchKnowledgeFiletype({
        space_id: "global_legacy",
        method: "knowledge_filetype_judgement",
        params: { phase: "supported", space_id: "other" },
      }),
    KnowledgeFiletypeCoreError,
  );
  assert.throws(
    () =>
      dispatchKnowledgeFiletype({
        space_id: "global_legacy",
        method: "knowledge_filetype_judgement",
        params: {
          phase: "supported",
          knowledge_filetype_space_id: "other",
        },
      }),
    KnowledgeFiletypeCoreError,
  );
  assert.throws(() => call({ phase: "nope" }), KnowledgeFiletypeCoreError);
  assert.throws(
    () =>
      dispatchKnowledgeFiletype({
        space_id: "global_legacy",
        method: "nope",
        params: {},
      }),
    KnowledgeFiletypeCoreError,
  );
  assert.throws(
    () =>
      dispatchKnowledgeFiletype({
        method: "knowledge_filetype_judgement",
        params: { phase: "supported" },
      }),
    KnowledgeFiletypeCoreError,
  );
});
