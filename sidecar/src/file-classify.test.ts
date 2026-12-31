import assert from "node:assert/strict";
import test from "node:test";
import { dispatchFileClassify } from "./file-classify.ts";

function facts(over: Record<string, unknown> = {}): Record<string, unknown> {
  return {
    keyword_hits: { invoice: false, contract: false },
    extension_hits: {
      image: false,
      sheet: false,
      document: false,
      audio: false,
      video: false,
      archive: false,
    },
    lowered_error: false,
    ...over,
  };
}

function call(params: Record<string, unknown>) {
  return dispatchFileClassify({
    space_id: "global_legacy",
    method: "classify",
    params,
  }) as Record<string, unknown>;
}

test("keyword groups precede extension groups, invoice first", () => {
  assert.deepEqual(
    call(facts({
      keyword_hits: { invoice: true, contract: true },
      extension_hits: { image: true },
    })),
    {
      source: "judged",
      group: "发票",
      method: "rule",
      reason: "文件名/路径里有发票相关的词，按规则分的。",
    },
  );
  assert.equal(
    call(facts({ keyword_hits: { invoice: false, contract: true } })).group,
    "合同",
  );
});

test("lowered error replays only after keyword groups miss", () => {
  assert.deepEqual(call(facts({ lowered_error: true })), {
    source: "error",
    fact: "lowered",
  });
  assert.equal(
    call(facts({
      keyword_hits: { invoice: true, contract: false },
      lowered_error: true,
    })).group,
    "发票",
  );
});

test("extension groups in catalogue order with first-ext reason", () => {
  const order: Array<[string, string, string]> = [
    ["image", "图片", ".png"],
    ["sheet", "表格", ".xls"],
    ["document", "文档", ".doc"],
    ["audio", "音频", ".mp3"],
    ["video", "视频", ".mp4"],
    ["archive", "压缩包", ".zip"],
  ];
  for (const [key, group, ext] of order) {
    const hits: Record<string, boolean> = {};
    for (const [k] of order) hits[k] = true;
    // first true in order wins: enable only from this group onward
    let seen = false;
    for (const [k] of order) {
      if (k === key) seen = true;
      hits[k] = seen;
    }
    assert.deepEqual(call(facts({ extension_hits: hits })), {
      source: "judged",
      group,
      method: "rule",
      reason: `扩展名是 ${ext} 这一类，按规则分的。`,
    });
  }
});

test("no hit falls to other", () => {
  assert.deepEqual(call(facts()), {
    source: "judged",
    group: "其他",
    method: "rule",
    reason: "没匹配上任何规则，先放“其他”。",
  });
});

test("space guard refuses cross-space claim and missing space", () => {
  assert.throws(
    () => call(facts({ space_id: "other-space" })),
    /space does not match/,
  );
  assert.throws(
    () => call(facts({ file_classify_space_id: "other-space" })),
    /space does not match/,
  );
  assert.throws(
    () => dispatchFileClassify({ space_id: "", method: "classify", params: facts() }),
    /space_id is required/,
  );
});

test("unknown method refused", () => {
  assert.throws(
    () => dispatchFileClassify({
      space_id: "global_legacy",
      method: "nope",
      params: facts(),
    }),
    /unknown file classify method/,
  );
});
