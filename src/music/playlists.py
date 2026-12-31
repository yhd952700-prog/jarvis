"""歌单/曲目元数据管理：SQLite 单权威、Space 隔离、版权备注随曲目走。

歌单是 Jarvis 能力之一（归六核心之对话与项目空间/真实执行），
不建第二系统：身份/Space/审批仍归 Jarvis 唯一权威，本模块只存
歌单与曲目元数据。每行带 space_id，所有读写都以 space_id 为
作用域——跨 Space 读不到、加不进、删不掉（负测在
tests/test_music_midi_playlist.py）。判定唯一权威是 TS core
sidecar/src/music-playlists-judgement.ts（IPC
music.playlists，dual-engine 302批A）；本模块只按旧序探针
typed facts 并本地回填原文，核心不可用 fail-closed。
license_note 记录素材版权
（CC-BY 署名、商用授权等），不替用户判定版权是否清白。
"""

from __future__ import annotations

import os
import sqlite3
import stat
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Optional, Union

from src.common.sqlite_connection import connect_sqlite
from src.common.audio_value import (
    MAX_AUDIO_ID_CHARS,
    MAX_AUDIO_PATH_CHARS,
    MAX_PLAYLIST_POSITION,
    MAX_PLAYLISTS_PER_SPACE,
    MAX_TRACKS_PER_PLAYLIST,
    audio_action_or_raise,
    audio_duration_or_none,
    audio_duration_read_clean,
    audio_id_or_raise,
    audio_id_read_clean,
    audio_position_or_raise,
    audio_text_or_raise,
    audio_text_read_clean,
    audio_verdict_or_raise,
)


@dataclass(frozen=True)
class Playlist:
    id: str
    space_id: str
    name: str
    created_at: str

    def __post_init__(self) -> None:
        # Direct-construction garbage judged (audio-check-b);
        # stock rows are cleaned before construction instead.
        # Frozen (track-check): a judged row mutated afterwards
        # rode secret text into presentation unchecked.
        object.__setattr__(self, "id", audio_id_or_raise(self.id, "id"))
        object.__setattr__(
            self, "space_id", audio_id_or_raise(self.space_id, "space_id"))
        object.__setattr__(
            self, "name",
            audio_text_or_raise(self.name, "name").strip())
        object.__setattr__(
            self, "created_at", audio_text_or_raise(
                self.created_at, "created_at",
                MAX_AUDIO_ID_CHARS).strip())


@dataclass(frozen=True)
class Track:
    id: str
    playlist_id: str
    space_id: str
    title: str
    artist: str = ""
    album: str = ""
    duration_seconds: Optional[float] = None
    source_path: str = ""
    license_note: str = ""

    def __post_init__(self) -> None:
        # Frozen + canonical text (track-check): title/name
        # were stripped by callers while artist/album/path/
        # license kept padding, and a mutated judged track
        # rode secret text into presentation unchecked.
        object.__setattr__(self, "id", audio_id_or_raise(self.id, "id"))
        object.__setattr__(self, "playlist_id", audio_id_or_raise(
            self.playlist_id, "playlist_id"))
        object.__setattr__(
            self, "space_id", audio_id_or_raise(self.space_id, "space_id"))
        for field_name, cap in (
                ("title", None), ("artist", None), ("album", None),
                ("source_path", MAX_AUDIO_PATH_CHARS),
                ("license_note", None)):
            value = getattr(self, field_name)
            judged = (audio_text_or_raise(value, field_name)
                      if cap is None else audio_text_or_raise(
                          value, field_name, cap))
            object.__setattr__(self, field_name, judged.strip())
        object.__setattr__(
            self, "duration_seconds",
            audio_duration_or_none(self.duration_seconds))


def _playlist_from_row(row) -> Optional[Playlist]:
    # Stock tampered rows cleaned, never rewritten/deleted (b):
    # garbage identity skips the row, descriptive text cleans.
    item = dict(row)
    playlist_id = audio_id_read_clean(item.get("id"))
    space_id = audio_id_read_clean(item.get("space_id"))
    if playlist_id is None or space_id is None:
        return None
    return Playlist(
        id=playlist_id, space_id=space_id,
        name=audio_text_read_clean(item.get("name")),
        created_at=audio_text_read_clean(
            item.get("created_at"), MAX_AUDIO_ID_CHARS))


def _track_from_row(row) -> Optional[Track]:
    item = dict(row)
    track_id = audio_id_read_clean(item.get("id"))
    playlist_id = audio_id_read_clean(item.get("playlist_id"))
    space_id = audio_id_read_clean(item.get("space_id"))
    if track_id is None or playlist_id is None or space_id is None:
        return None
    return Track(
        id=track_id, playlist_id=playlist_id, space_id=space_id,
        title=audio_text_read_clean(item.get("title")),
        artist=audio_text_read_clean(item.get("artist")),
        album=audio_text_read_clean(item.get("album")),
        duration_seconds=audio_duration_read_clean(
            item.get("duration_seconds")),
        source_path=audio_text_read_clean(
            item.get("source_path"), MAX_AUDIO_PATH_CHARS),
        license_note=audio_text_read_clean(
            item.get("license_note")))


_PHASE_ACTIONS = {
    "space": ("ok", "raise_space"),
    "create": ("create", "raise_space", "raise_name"),
    "add_track": ("add", "raise_space", "raise_title",
                  "raise_missing"),
}


def _judge(cleaned_space: str, phase: str, params: dict) -> dict:
    from src.dual_engine import music_playlists_judgement as contract

    verdict = audio_verdict_or_raise(contract.judge(
        "music_playlists",
        contract.envelope_space_id(cleaned_space),
        {"phase": phase, **params}))
    allowed = _PHASE_ACTIONS.get(phase)
    if allowed is not None:
        # Unknown/evil actions never fall through to a write (b).
        audio_action_or_raise(verdict.get("action"), allowed)
    return verdict


def _require_space(space_id: str) -> str:
    """Space gate verdict is the TS core's (IPC
    music.playlists); Python only probes the
    stripped length and refills the local text."""
    cleaned = audio_text_or_raise(space_id, "space_id", MAX_AUDIO_ID_CHARS).strip()
    verdict = _judge(cleaned, "space", {"space_len": len(cleaned)})
    if verdict.get("action") == "raise_space":
        raise ValueError("space_id is required (fail-closed, no global bucket)")
    return cleaned


# library-check: stock rows whose identity columns carry
# padding presented stripped in list yet were unreachable by
# get/delete/add/list_tracks (identity split). Match the
# canonical stripped text, text-typed rows only, everywhere.
def _id_match(column: str) -> str:
    return f"typeof({column}) = 'text' AND TRIM({column}) = ?"


def _store_path_or_raise(path: Union[str, Path]) -> Path:
    """Operator-chosen local store file, not audio content.

    ci54: ``audio_path_or_raise`` judges a path as audio
    title/identity text, so a legitimate directory segment like
    ``test_space_and_name_gates0`` (labelled-name shape) refused
    the store. The store path only needs shape judgement: exact
    str/Path, bounded, no control/bidi, no secret-shaped value.
    The regular-file/symlink gate in ``PlaylistStore`` stays.
    """
    import pathlib

    if type(path) is str:
        raw = path
    elif type(path) in (pathlib.PosixPath, pathlib.WindowsPath):
        raw = os.fspath(path)
    else:
        raise ValueError("playlist store path must be a file")
    from src.common.redaction import contains_secret

    if not raw or len(raw) > MAX_AUDIO_PATH_CHARS or any(
            ord(c) < 0x20 or ord(c) == 0x7F
            or c in "\u202a\u202b\u202c\u202d\u202e"
            "\u2066\u2067\u2068\u2069"
            for c in raw) or contains_secret(raw):
        raise ValueError("playlist store path must be a file")
    return Path(raw)


class PlaylistStore:
    """一个 SQLite 文件存全部 Space 的歌单，靠 space_id 列隔离。"""

    def __init__(self, path: Union[str, Path]) -> None:
        self.path = _store_path_or_raise(path)
        # playlist-check: a symlinked/FIFO store path followed
        # to a victim file / leaked raw sqlite errors; only a
        # regular file (or a fresh path) is a store.
        try:
            mode = os.lstat(self.path).st_mode
        except FileNotFoundError:
            mode = None
        except OSError as exc:
            raise ValueError(
                "playlist store path must be a file") from exc
        if mode is not None and not stat.S_ISREG(mode):
            raise ValueError("playlist store path must be a file")
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            raise ValueError(
                "playlist store path must be a file") from exc
        try:
            self._init_schema()
        except sqlite3.Error as exc:
            raise ValueError(
                "playlist store path must be a file") from exc

    def _init_schema(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """CREATE TABLE IF NOT EXISTS music_playlists (
                    id TEXT PRIMARY KEY, space_id TEXT NOT NULL,
                    name TEXT NOT NULL, created_at TEXT NOT NULL)"""
            )
            conn.execute(
                """CREATE TABLE IF NOT EXISTS music_tracks (
                    id TEXT PRIMARY KEY, playlist_id TEXT NOT NULL,
                    space_id TEXT NOT NULL, title TEXT NOT NULL,
                    artist TEXT NOT NULL DEFAULT '',
                    album TEXT NOT NULL DEFAULT '',
                    duration_seconds REAL,
                    source_path TEXT NOT NULL DEFAULT '',
                    license_note TEXT NOT NULL DEFAULT '',
                    position INTEGER NOT NULL DEFAULT 0)"""
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_music_playlists_space "
                "ON music_playlists(space_id)"
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_music_tracks_playlist "
                "ON music_tracks(playlist_id, space_id)"
            )

            # playlist-check: a tampered stock DB carried an
            # AFTER INSERT trigger deleting other Spaces' rows
            # and views/wrong columns leaked raw sqlite errors.
            # Triggers/views on our tables and missing columns
            # refuse neutrally; stock rows are never deleted.
            objects = conn.execute(
                "SELECT type, name, tbl_name FROM sqlite_master "
                "WHERE tbl_name IN ('music_playlists', "
                "'music_tracks')").fetchall()
            for kind, name, _tbl in objects:
                if kind == "trigger" or (
                        name in ("music_playlists", "music_tracks")
                        and kind != "table"):
                    raise ValueError(
                        "playlist store schema refused")
                # track-check: a tampered UNIQUE index made
                # add_track leak raw sqlite IntegrityError;
                # only our two indexes + PK autoindexes stand.
                if kind == "index" and name not in (
                        "idx_music_playlists_space",
                        "idx_music_tracks_playlist") and not (
                            name or "").startswith(
                                "sqlite_autoindex_"):
                    raise ValueError(
                        "playlist store schema refused")
            # library-check: column names alone stood while a
            # tampered INTEGER space_id / TEXT position affinity
            # converted judged values on insert, so create/add
            # reported success yet rows stayed invisible. Column
            # order (positional INSERT), type, NOT NULL, default
            # and PK must match the emitted schema exactly.
            expected = {
                "music_playlists": [
                    ("id", "TEXT", 0, None, 1),
                    ("space_id", "TEXT", 1, None, 0),
                    ("name", "TEXT", 1, None, 0),
                    ("created_at", "TEXT", 1, None, 0)],
                "music_tracks": [
                    ("id", "TEXT", 0, None, 1),
                    ("playlist_id", "TEXT", 1, None, 0),
                    ("space_id", "TEXT", 1, None, 0),
                    ("title", "TEXT", 1, None, 0),
                    ("artist", "TEXT", 1, "''", 0),
                    ("album", "TEXT", 1, "''", 0),
                    ("duration_seconds", "REAL", 0, None, 0),
                    ("source_path", "TEXT", 1, "''", 0),
                    ("license_note", "TEXT", 1, "''", 0),
                    ("position", "INTEGER", 1, "0", 0)],
            }
            for table, columns in expected.items():
                actual = [
                    (row[1], (row[2] or "").upper(), row[3],
                     row[4], row[5])
                    for row in conn.execute(
                        f"PRAGMA table_info({table})")]
                if columns != actual:
                    raise ValueError(
                        "playlist store schema refused")

    def _connect(self) -> sqlite3.Connection:
        conn = connect_sqlite(str(self.path), timeout=5.0)
        conn.row_factory = sqlite3.Row
        return conn

    def create_playlist(self, space_id: str, name: str) -> Playlist:
        cleaned = audio_text_or_raise(space_id, "space_id", MAX_AUDIO_ID_CHARS).strip()
        name = audio_text_or_raise(name, "name")
        verdict = _judge(cleaned, "create", {
            "space_len": len(cleaned),
            "name_len": len(name.strip()) if cleaned else 0,
        })
        if verdict.get("action") == "raise_space":
            raise ValueError(
                "space_id is required (fail-closed, no global bucket)")
        if verdict.get("action") == "raise_name":
            raise ValueError("playlist name is required")
        space_id = cleaned
        playlist = Playlist(
            id=uuid.uuid4().hex, space_id=space_id, name=name.strip(),
            created_at=datetime.now(timezone.utc).isoformat(),
        )
        try:
            with self._connect() as conn:
                # track-check: creation past the list cap
                # succeeded yet stayed invisible (unbounded
                # growth, fake success); refuse at the cap
                # under the write lock.
                conn.execute("BEGIN IMMEDIATE")
                count = conn.execute(
                    "SELECT count(*) FROM music_playlists "
                    f"WHERE {_id_match('space_id')}", (space_id,)).fetchone()[0]
                if type(count) is not int or \
                        count >= MAX_PLAYLISTS_PER_SPACE:
                    raise ValueError("playlist limit refused")
                conn.execute(
                    "INSERT INTO music_playlists VALUES (?, ?, ?, ?)",
                    (playlist.id, playlist.space_id, playlist.name,
                     playlist.created_at),
                )
        except sqlite3.Error as exc:
            raise ValueError("playlist store refused") from exc
        return playlist

    def list_playlists(self, space_id: str) -> List[Playlist]:
        space_id = _require_space(space_id)
        try:
            with self._connect() as conn:
                rows = conn.execute(
                    f"SELECT * FROM music_playlists WHERE {_id_match('space_id')} "
                    "ORDER BY created_at, id LIMIT ?",
                    (space_id, MAX_PLAYLISTS_PER_SPACE),
                ).fetchall()
        except sqlite3.Error as exc:
            raise ValueError("playlist store refused") from exc
        out, seen = [], set()
        for row in rows:
            playlist = _playlist_from_row(row)
            if playlist is not None and playlist.id not in seen:
                seen.add(playlist.id)
                out.append(playlist)
        return out

    def get_playlist(self, space_id: str, playlist_id: str) -> Optional[Playlist]:
        space_id = _require_space(space_id)
        playlist_id = audio_text_or_raise(playlist_id, "playlist_id", MAX_AUDIO_ID_CHARS).strip()
        try:
            with self._connect() as conn:
                row = conn.execute(
                    "SELECT * FROM music_playlists "
                    f"WHERE {_id_match('id')} AND {_id_match('space_id')}",
                    (playlist_id, space_id),
                ).fetchone()
        except sqlite3.Error as exc:
            raise ValueError("playlist store refused") from exc
        return _playlist_from_row(row) if row else None

    def delete_playlist(self, space_id: str, playlist_id: str) -> bool:
        space_id = _require_space(space_id)
        playlist_id = audio_text_or_raise(playlist_id, "playlist_id", MAX_AUDIO_ID_CHARS).strip()
        try:
            return self._delete_playlist(space_id, playlist_id)
        except sqlite3.Error as exc:
            raise ValueError("playlist store refused") from exc

    def _delete_playlist(self, space_id, playlist_id):
        with self._connect() as conn:
            cur = conn.execute(
                f"DELETE FROM music_playlists WHERE {_id_match('id')} "
                f"AND {_id_match('space_id')}",
                (playlist_id, space_id),
            )
            verdict = _judge(space_id, "delete", {
                "space_len": len(space_id),
                "rowcount": int(cur.rowcount),
            })
            # Verdict must agree with the executor fact (b):
            # a tampered "false" string used to fake-delete and
            # cascade; inconsistency raises inside the sqlite
            # transaction, rolling the delete back.
            deleted = cur.rowcount > 0
            if verdict.get("deleted") is not deleted \
                    or verdict.get("cascade") is not deleted:
                raise ValueError("playlist delete verdict refused")
            if deleted:
                conn.execute(
                    f"DELETE FROM music_tracks WHERE {_id_match('playlist_id')} "
                    f"AND {_id_match('space_id')}", (playlist_id, space_id),
                )
            return deleted

    def add_track(
        self, space_id: str, playlist_id: str, *, title: str,
        artist: str = "", album: str = "",
        duration_seconds: Optional[float] = None,
        source_path: str = "", license_note: str = "",
    ) -> Track:
        cleaned = audio_text_or_raise(space_id, "space_id", MAX_AUDIO_ID_CHARS).strip()
        playlist_id = audio_text_or_raise(playlist_id, "playlist_id", MAX_AUDIO_ID_CHARS).strip()
        title = audio_text_or_raise(title, "title")
        artist = audio_text_or_raise(artist, "artist")
        album = audio_text_or_raise(album, "album")
        source_path = audio_text_or_raise(
            source_path, "source_path", MAX_AUDIO_PATH_CHARS)
        license_note = audio_text_or_raise(
            license_note, "license_note")
        duration_seconds = audio_duration_or_none(duration_seconds)
        exists = False
        max_position = None
        if cleaned:
            try:
                with self._connect() as conn:
                    exists = conn.execute(
                        "SELECT 1 FROM music_playlists "
                        f"WHERE {_id_match('id')} AND {_id_match('space_id')}",
                        (playlist_id, cleaned),
                    ).fetchone() is not None
                    if exists:
                        # playlist-check: unscoped MAX let another
                        # Space's tampered track inflate/block this
                        # Space's position.
                        max_position = conn.execute(
                            "SELECT MAX(position) FROM music_tracks "
                            f"WHERE {_id_match('playlist_id')} AND {_id_match('space_id')} "
                            "AND typeof(position) = 'integer' "
                            "AND position BETWEEN 0 AND ? ",
                            (playlist_id, cleaned,
                             MAX_PLAYLIST_POSITION),
                        ).fetchone()[0]
            except sqlite3.Error as exc:
                raise ValueError("playlist store refused") from exc
        if max_position is not None and (
                type(max_position) is not int
                or not 0 <= max_position <= MAX_PLAYLIST_POSITION):
            raise ValueError("playlist position refused")
        verdict = _judge(cleaned, "add_track", {
            "space_len": len(cleaned),
            "title_len": len(title.strip()) if cleaned else 0,
            "exists": exists,
            "max_position": max_position,
        })
        if verdict.get("action") == "raise_space":
            raise ValueError(
                "space_id is required (fail-closed, no global bucket)")
        if verdict.get("action") == "raise_title":
            raise ValueError("track title is required")
        if verdict.get("action") == "raise_missing":
            raise KeyError("playlist not found in this space")
        space_id = cleaned
        track = Track(
            id=uuid.uuid4().hex, playlist_id=playlist_id, space_id=space_id,
            title=title.strip(), artist=artist, album=album,
            duration_seconds=duration_seconds, source_path=source_path,
            license_note=license_note,
        )
        position = audio_position_or_raise(
            verdict.get("position"))
        expected = 0 if max_position is None else max_position + 1
        if position != expected:
            raise ValueError("playlist position refused")
        try:
            with self._connect() as conn:
                # playlist-check: exists/max were probed in an
                # earlier connection; a concurrent delete/add
                # orphaned the track or duplicated the position.
                # Recheck under BEGIN IMMEDIATE, refuse on drift.
                conn.execute("BEGIN IMMEDIATE")
                still = conn.execute(
                    "SELECT 1 FROM music_playlists "
                    f"WHERE {_id_match('id')} AND {_id_match('space_id')}",
                    (playlist_id, space_id)).fetchone()
                current_max = conn.execute(
                    "SELECT MAX(position) FROM music_tracks "
                    f"WHERE {_id_match('playlist_id')} AND {_id_match('space_id')} "
                    "AND typeof(position) = 'integer' "
                    "AND position BETWEEN 0 AND ?",
                    (playlist_id, space_id,
                     MAX_PLAYLIST_POSITION)).fetchone()[0]
                if still is None or current_max != max_position:
                    raise ValueError("playlist position refused")
                # track-check: adding past the list cap
                # succeeded yet stayed invisible; refuse.
                count = conn.execute(
                    "SELECT count(*) FROM music_tracks "
                    f"WHERE {_id_match('playlist_id')} AND {_id_match('space_id')}",
                    (playlist_id, space_id)).fetchone()[0]
                if type(count) is not int or \
                        count >= MAX_TRACKS_PER_PLAYLIST:
                    raise ValueError("playlist track limit refused")
                conn.execute(
                    "INSERT INTO music_tracks VALUES "
                    "(?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    (track.id, track.playlist_id, track.space_id, track.title,
                     track.artist, track.album, track.duration_seconds,
                     track.source_path, track.license_note, position),
                )
        except sqlite3.Error as exc:
            raise ValueError("playlist store refused") from exc
        return track

    def list_tracks(self, space_id: str, playlist_id: str) -> List[Track]:
        space_id = _require_space(space_id)
        playlist_id = audio_text_or_raise(playlist_id, "playlist_id", MAX_AUDIO_ID_CHARS).strip()
        try:
            with self._connect() as conn:
                # track-check: tampered negative/text/float
                # positions reordered presentation and ate
                # the list cap; only judged positions list
                # (stock rows kept, never deleted).
                rows = conn.execute(
                    "SELECT id, playlist_id, space_id, title, artist, "
                    "album, duration_seconds, source_path, license_note "
                    f"FROM music_tracks WHERE {_id_match('playlist_id')} "
                    f"AND {_id_match('space_id')} "
                    "AND typeof(position) = 'integer' "
                    "AND position BETWEEN 0 AND ? "
                    "ORDER BY position, id LIMIT ?",
                    (playlist_id, space_id, MAX_PLAYLIST_POSITION,
                     MAX_TRACKS_PER_PLAYLIST),
                ).fetchall()
        except sqlite3.Error as exc:
            raise ValueError("playlist store refused") from exc
        out, seen = [], set()
        for row in rows:
            track = _track_from_row(row)
            if track is not None and track.id not in seen:
                seen.add(track.id)
                out.append(track)
        return out
