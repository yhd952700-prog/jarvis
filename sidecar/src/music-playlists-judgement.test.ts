import assert from "node:assert/strict";
import test from "node:test";

import {
  dispatchMusicPlaylists,
  MusicPlaylistsCoreError,
} from "./music-playlists-judgement.ts";

function call(params: Record<string, unknown>) {
  return dispatchMusicPlaylists({
    space_id: "space-a",
    method: "music_playlists",
    params,
  });
}

test("space and create gates in old order", () => {
  assert.deepEqual(
    call({ phase: "space", space_len: 0 }),
    { action: "raise_space" });
  assert.deepEqual(
    call({ phase: "space", space_len: 3 }),
    { action: "ok" });
  // Space gate precedes the name gate.
  assert.deepEqual(
    call({ phase: "create", space_len: 0, name_len: 0 }),
    { action: "raise_space" });
  assert.deepEqual(
    call({ phase: "create", space_len: 3, name_len: 0 }),
    { action: "raise_name" });
  assert.deepEqual(
    call({ phase: "create", space_len: 3, name_len: 4 }),
    { action: "create" });
});

test("delete cascade gate", () => {
  assert.deepEqual(
    call({ phase: "delete", space_len: 3, rowcount: 1 }),
    { deleted: true, cascade: true });
  assert.deepEqual(
    call({ phase: "delete", space_len: 3, rowcount: 0 }),
    { deleted: false, cascade: false });
});

test("add track gates and position", () => {
  assert.deepEqual(
    call({
      phase: "add_track", space_len: 0, title_len: 0,
      exists: false, max_position: null,
    }),
    { action: "raise_space" });
  assert.deepEqual(
    call({
      phase: "add_track", space_len: 3, title_len: 0,
      exists: false, max_position: null,
    }),
    { action: "raise_title" });
  assert.deepEqual(
    call({
      phase: "add_track", space_len: 3, title_len: 2,
      exists: false, max_position: null,
    }),
    { action: "raise_missing" });
  assert.deepEqual(
    call({
      phase: "add_track", space_len: 3, title_len: 2,
      exists: true, max_position: null,
    }),
    { action: "add", position: 0 });
  assert.deepEqual(
    call({
      phase: "add_track", space_len: 3, title_len: 2,
      exists: true, max_position: 4,
    }),
    { action: "add", position: 5 });
});

test("space mismatch refused", () => {
  assert.throws(
    () => call({
      phase: "space", space_len: 3,
      music_playlists_space_id: "other",
    }),
    MusicPlaylistsCoreError);
});
