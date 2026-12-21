"""歌单/曲目元数据管理：SQLite 单权威、Space 隔离、版权备注随曲目走。

歌单是 Jarvis 能力之一（归六核心之对话与项目空间/真实执行），
不建第二系统：身份/Space/审批仍归 Jarvis 唯一权威，本模块只存
歌单与曲目元数据。每行带 space_id，所有读写都以 space_id 为
作用域——跨 Space 读不到、加不进、删不掉（负测在
tests/test_music_midi_playlist.py）。license_note 记录素材版权
（CC-BY 署名、商用授权等），不替用户判定版权是否清白。
"""

from __future__ import annotations

import sqlite3
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Optional, Union


@dataclass
class Playlist:
    id: str
    space_id: str
    name: str
    created_at: str


@dataclass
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


def _require_space(space_id: str) -> str:
    cleaned = (space_id or "").strip()
    if not cleaned:
        raise ValueError("space_id is required (fail-closed, no global bucket)")
    return cleaned


class PlaylistStore:
    """一个 SQLite 文件存全部 Space 的歌单，靠 space_id 列隔离。"""

    def __init__(self, path: Union[str, Path]) -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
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

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.path))
        conn.row_factory = sqlite3.Row
        return conn

    def create_playlist(self, space_id: str, name: str) -> Playlist:
        space_id = _require_space(space_id)
        if not (name or "").strip():
            raise ValueError("playlist name is required")
        playlist = Playlist(
            id=uuid.uuid4().hex, space_id=space_id, name=name.strip(),
            created_at=datetime.now(timezone.utc).isoformat(),
        )
        with self._connect() as conn:
            conn.execute(
                "INSERT INTO music_playlists VALUES (?, ?, ?, ?)",
                (playlist.id, playlist.space_id, playlist.name,
                 playlist.created_at),
            )
        return playlist

    def list_playlists(self, space_id: str) -> List[Playlist]:
        space_id = _require_space(space_id)
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM music_playlists WHERE space_id = ? "
                "ORDER BY created_at, id", (space_id,),
            ).fetchall()
        return [Playlist(**dict(row)) for row in rows]

    def get_playlist(self, space_id: str, playlist_id: str) -> Optional[Playlist]:
        space_id = _require_space(space_id)
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM music_playlists WHERE id = ? AND space_id = ?",
                (playlist_id, space_id),
            ).fetchone()
        return Playlist(**dict(row)) if row else None

    def delete_playlist(self, space_id: str, playlist_id: str) -> bool:
        space_id = _require_space(space_id)
        with self._connect() as conn:
            cur = conn.execute(
                "DELETE FROM music_playlists WHERE id = ? AND space_id = ?",
                (playlist_id, space_id),
            )
            if cur.rowcount:
                conn.execute(
                    "DELETE FROM music_tracks WHERE playlist_id = ? "
                    "AND space_id = ?", (playlist_id, space_id),
                )
            return bool(cur.rowcount)

    def add_track(
        self, space_id: str, playlist_id: str, *, title: str,
        artist: str = "", album: str = "",
        duration_seconds: Optional[float] = None,
        source_path: str = "", license_note: str = "",
    ) -> Track:
        space_id = _require_space(space_id)
        if not (title or "").strip():
            raise ValueError("track title is required")
        if self.get_playlist(space_id, playlist_id) is None:
            raise KeyError("playlist not found in this space")
        track = Track(
            id=uuid.uuid4().hex, playlist_id=playlist_id, space_id=space_id,
            title=title.strip(), artist=artist, album=album,
            duration_seconds=duration_seconds, source_path=source_path,
            license_note=license_note,
        )
        with self._connect() as conn:
            position = conn.execute(
                "SELECT COALESCE(MAX(position), -1) + 1 FROM music_tracks "
                "WHERE playlist_id = ?", (playlist_id,),
            ).fetchone()[0]
            conn.execute(
                "INSERT INTO music_tracks VALUES "
                "(?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (track.id, track.playlist_id, track.space_id, track.title,
                 track.artist, track.album, track.duration_seconds,
                 track.source_path, track.license_note, position),
            )
        return track

    def list_tracks(self, space_id: str, playlist_id: str) -> List[Track]:
        space_id = _require_space(space_id)
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT id, playlist_id, space_id, title, artist, album, "
                "duration_seconds, source_path, license_note "
                "FROM music_tracks WHERE playlist_id = ? AND space_id = ? "
                "ORDER BY position, id", (playlist_id, space_id),
            ).fetchall()
        return [Track(**dict(row)) for row in rows]
