"""音频面形状判定唯一权威（audio-check 2026-12-26，续批 b）。

只判形状，不判业务：wav 样本须一维真数字（二维立体声原静默
交织成单声道、None/标量原变一帧、bool/str/object 原漏 numpy
报错）；歌单文本/身份须真文本（容器原 AttributeError/sqlite
ProgrammingError 漏出）；曲目时长须有限非负真数字（NaN/inf/
负/字符串/bool 原照存，NaN 落库变 NULL 与返回不一致）；音频
元数据路径须真路径（容器原 TypeError 漏出），MP3 只读 ID3
标签头有界字节（原全文件 read_bytes + IPC 列表，大文件必超
1MB IPC 上限报 sidecar 不可用且全量入内存）。判定类业务
（扩展名分派/ID3 帧选取/歌单 Space 门/位置）仍归 TS 核，
本模块不复制。

续批 b 残留：evil 数值子类 __float__ 造时长、巨 int float()
崩、secret/bidi/surrogate/巨型文本与路径骑行进库与面板、
evil PathLike __fspath__ 造路径、evil 容器/数组钩子造样本、
存量坏行与篡改 verdict 原样回填。现全 exact 类型、有界、
secret 形拒绝（委托 session_value 扫描，无第二份），读面
清洗不回写不删存量坏行。

续批 d 残留：agent:/bot:/space:/human: 等命名空间前缀照作
歌单/曲目/空间第二身份（审批/预算/成员面早已拒绝），包围
标记/隐形填充/私用区/未分配码点照骑标题与路径，歌单
params -0.0 第二零。现委托 approval/principal 权威同判，
params 归一 +0.0；llama3:8b、café、中文、emoji 标题保留。

续批 e 残留：拆分 secret（s.k-/ghp/）照骑标题/路径/params，
alice:ads 与 a..b 第二身份，行首组合标记，%2e%2e 编码穿越
路径，params 大小写影子重复键与 jwt/csrf 同义词键，巨型
时长上限 float() 崩，evil verdict 键。现委托 grant/auth
权威同判；llama3:8b、track.1、100% coverage 保留。
"""
from __future__ import annotations

import math
import os
import pathlib
import stat
import unicodedata
from pathlib import Path
from typing import Any

#: ID3 标签有界读上限：data_bytes 以 JSON 数字列表过 IPC
#: （1MB 体上限，每字节至多 4 字符），200KB 标签稳在限内；
#: 超限标签的尾部帧按 TS「截断帧不赋值」口径不赋值。
MAX_ID3_TAG_BYTES = 200_000

#: 曲目时长上限（一年秒数）：有限非负之外再封顶，防天文数字。
MAX_TRACK_DURATION_SECONDS = 31_536_000.0
#: 无显式上限时长的绝对封顶（元数据/MIDI）：防 1e308 骑行。
MAX_AUDIO_DURATION_SECONDS = 1e15
#: 音频文本（标题/艺人/专辑/歌单名/版权备注）有界上限。
MAX_AUDIO_TEXT_CHARS = 10_000
#: 身份文本（space/playlist/track id、format）有界上限。
MAX_AUDIO_ID_CHARS = 256
#: 音频/歌单文件路径有界上限。
MAX_AUDIO_PATH_CHARS = 4096
#: wav 样本数上限（16kHz 约 52 分钟）：防无界物化/编码。
MAX_WAV_SAMPLES = 50_000_000
#: 歌单位置上限：篡改 verdict/存量 position 不造天文位置。
MAX_PLAYLIST_POSITION = 10_000_000


def _bad_text(text: str) -> bool:
    """Secret-shaped / bidi / surrogate / control never rides.

    Enclosing marks, CGJ/tag suffixes, invisible fillers and
    private-use / unassigned codepoints were shadow spellings
    riding titles and paths verbatim (audio-check-d);
    judgement delegates to the approval/principal authorities,
    no second table.
    """
    from src.common.approval_value import _invisible
    from src.common.grant_value import _split_secret
    from src.common.principal_names import _INVISIBLE_FILLERS
    from src.common.session_value import secret_shaped_text

    # Separator-split secret is the same secret (e); a leading
    # combining mark has no base letter to attach to.
    if secret_shaped_text(text) or _split_secret(text) \
            or _invisible(text, body=True):
        return True
    if text and unicodedata.category(text[0]).startswith("M"):
        return True
    return any(
        unicodedata.category(c) in ("Cf", "Cs", "Co", "Cn")
        or c in _INVISIBLE_FILLERS
        or (ord(c) < 0x20 and c not in "\n\t")
        or ord(c) == 0x7F
        for c in text)


def _namespace_identity(judged: str) -> bool:
    """agent:/bot:/space:/human: ... is a namespace tag, not a
    bare playlist/track/space identity (audio-check-d);
    judgement delegates to the approval authority."""
    from src.common.approval_value import _reserved_identity

    return _reserved_identity(judged)


def _ads_or_double_dot(judged: str) -> bool:
    """alice:ads is a Windows ADS second identity and a..b a
    dot-segment shadow (e); llama3:8b / track.1 keep."""
    if ".." in judged:
        return True
    suffix = judged.rsplit(":", 1)[-1].casefold() \
        if ":" in judged else ""
    return suffix in ("ads", "$data")


def _judged_cap(cap: Any, ceiling: int) -> int | None:
    if type(cap) is not int or not 1 <= cap <= ceiling:
        return None
    return cap


def audio_text_or_raise(
        value: Any, field: str,
        max_chars: int = MAX_AUDIO_TEXT_CHARS) -> str:
    """有界真文本才过；None 读空串（旧空门语义保留给 TS 裁定）。

    Exact str only: evil subclasses, secret-shaped, bidi,
    surrogate, control and huge text never ride into the
    playlist DB or metadata faces (audio-check-b).
    """
    cap = _judged_cap(max_chars, 100_000)
    if cap is None:
        raise ValueError(f"{field} must be text")
    if value is None:
        return ""
    if type(value) is not str or len(value) > cap \
            or _bad_text(value):
        raise ValueError(f"{field} must be text")
    return value


def audio_id_or_raise(value: Any, field: str) -> str:
    """Non-empty bounded identity text (direct construction).

    Identity judgement delegates to the session authority
    (audio-check-c): fullwidth spellings were a second
    playlist/track/space identity beside the canonical one,
    and homoglyph/reserved/pure-punctuation spellings rode
    as identities; cafe/Chinese ids keep.
    """
    from src.common.session_value import session_id_or_none

    judged = session_id_or_none(value, MAX_AUDIO_ID_CHARS)
    if judged is None or _bad_text(judged) \
            or _namespace_identity(judged) \
            or _ads_or_double_dot(judged):
        raise ValueError(f"{field} must be text")
    return judged


def audio_text_read_clean(
        value: Any, max_chars: int = MAX_AUDIO_TEXT_CHARS) -> str:
    """存量/裁定读面清洗：垃圾/secret/bidi 读空，巨型截断。

    Never rewrites or deletes stock rows; descriptive fields
    only -- identity fields use audio_id_read_clean.
    """
    cap = _judged_cap(max_chars, 100_000)
    if cap is None or type(value) is not str \
            or len(value) > MAX_ID3_TAG_BYTES:
        return ""
    if _bad_text(value):
        return ""
    return value[:cap]


def audio_id_read_clean(value: Any) -> str | None:
    """存量身份读面清洗：垃圾身份读 None（调用方跳过该行）。"""
    from src.common.session_value import session_id_or_none

    judged = session_id_or_none(value, MAX_AUDIO_ID_CHARS)
    if judged is None or _bad_text(judged) \
            or _namespace_identity(judged) \
            or _ads_or_double_dot(judged):
        return None
    return judged


def audio_duration_or_none(
        value: Any,
        max_seconds: float | None = MAX_TRACK_DURATION_SECONDS,
) -> float | None:
    """时长：None 保留，exact 有限非负真数字（可封顶）才过。

    Evil numeric subclasses fabricated durations through
    __float__ and giant ints crashed float() with
    OverflowError instead of a judged refusal (b).
    """
    if value is None:
        return None
    if max_seconds is None:
        cap = MAX_AUDIO_DURATION_SECONDS
    elif type(max_seconds) is int \
            and 0 < max_seconds <= MAX_AUDIO_DURATION_SECONDS:
        cap = float(max_seconds)
    elif type(max_seconds) is float \
            and math.isfinite(max_seconds) \
            and 0 < max_seconds <= MAX_AUDIO_DURATION_SECONDS:
        cap = max_seconds
    else:
        raise ValueError("duration_seconds out of range")
    if type(value) not in (int, float):
        raise ValueError("duration_seconds must be a number")
    if type(value) is int and not 0 <= value <= cap:
        raise ValueError("duration_seconds out of range")
    seconds = float(value)
    if not math.isfinite(seconds) or seconds < 0 or seconds > cap:
        raise ValueError("duration_seconds out of range")
    # -0.0 was a second zero beside 0.0 (audio-check-c).
    return seconds + 0.0


def audio_duration_read_clean(value: Any) -> float | None:
    """存量坏行读面清洗：垃圾时长读 None，不回写（删数据待批）。"""
    try:
        return audio_duration_or_none(value)
    except ValueError:
        return None


def audio_positive_int_or_none(
        value: Any, field: str,
        max_value: int = 10_000_000) -> int | None:
    cap = _judged_cap(max_value, 100_000_000)
    if value is None:
        return None
    if cap is None or type(value) is not int \
            or not 0 < value <= cap:
        raise ValueError(f"{field} must be a positive integer")
    return value


def audio_path_or_raise(value: Any) -> Path:
    """Exact str / exact Path only, bounded, no secret/bidi.

    Evil PathLike __fspath__ fabricated arbitrary paths and
    secret/huge/NUL paths rode into decoders and stores (b).
    A caller-supplied symlink to a regular file stays the
    caller's own file; only the shape is judged here.
    """
    if type(value) is str:
        raw = value
    elif type(value) in (pathlib.PosixPath, pathlib.WindowsPath):
        raw = os.fspath(value)
    else:
        raise ValueError("audio path must be a filesystem path")
    from src.common.archive_value import _encoded_or_split_secret

    if type(raw) is not str or not raw \
            or len(raw) > MAX_AUDIO_PATH_CHARS or _bad_text(raw) \
            or _encoded_or_split_secret(raw):
        raise ValueError("audio path must be a filesystem path")
    return Path(raw)


def wav_samples_or_raise(samples: Any) -> Any:
    """一维真数字样本才过；二维/标量/None/bool/str/object 拒绝。

    Exact list/tuple snapshot or exact numpy ndarray only:
    evil containers/ndim/dtype hooks fabricated samples,
    evil float items fabricated values and giant int items
    crashed the float32 conversion (b).  Numeric cleaning
    (NaN silence, Inf clip) stays with wav_codec.
    """
    if type(samples) in (list, tuple):
        if len(samples) > MAX_WAV_SAMPLES:
            raise ValueError(
                "samples must be a one-dimensional number list")
        out = [item + 0.0 if type(item) is float else item
               for item in samples]
        for item in out:
            if type(item) not in (int, float) \
                    or (type(item) is int
                        and not -1_000_000_000 <= item
                        <= 1_000_000_000):
                raise ValueError(
                    "samples must be a one-dimensional number list")
        return out
    if type(samples).__module__ == "numpy" \
            and type(samples).__name__ == "ndarray":
        if samples.ndim != 1 or samples.size > MAX_WAV_SAMPLES \
                or samples.dtype.kind not in "fiu":
            raise ValueError(
                "samples must be a one-dimensional number list")
        return samples
    raise ValueError("samples must be a one-dimensional number list")


def audio_verdict_or_raise(value: Any) -> dict:
    """TS verdict refill shape: exact dict only, hooks never run."""
    if type(value) is not dict or len(value) > 1000:
        raise ValueError("audio verdict shape refused")
    for key in dict.keys(value):
        if type(key) is not str or len(key) > MAX_AUDIO_ID_CHARS \
                or _bad_text(key):
            raise ValueError("audio verdict shape refused")
    return value


def audio_action_or_raise(value: Any, allowed: Any) -> str:
    """Verdict action: exact str in the emitted set only."""
    if type(value) is str and type(allowed) in (tuple, frozenset) \
            and value in allowed:
        return value
    raise ValueError("audio verdict action refused")


def audio_position_or_raise(value: Any) -> int:
    """Playlist position refill: exact bounded int only."""
    if type(value) is int and 0 <= value <= MAX_PLAYLIST_POSITION:
        return value
    raise ValueError("playlist position refused")


def audio_duration_text_or_none(value: Any) -> float | None:
    """WAV duration_text refill: None or bounded finite text."""
    if value is None:
        return None
    if type(value) is not str or not value or len(value) > 64:
        raise ValueError("audio duration verdict refused")
    # Numeric-string spelling delegates to the timestamp
    # authority (audio-check-c): underscore shadow spellings
    # rode, fullwidth digits read the true value.
    from src.common.timestamp_value import _numeric_text

    parsed = _numeric_text(value)
    if parsed is None:
        raise ValueError("audio duration verdict refused")
    seconds = parsed + 0.0
    if not math.isfinite(seconds) or seconds < 0 \
            or seconds > MAX_AUDIO_DURATION_SECONDS:
        raise ValueError("audio duration verdict refused")
    return seconds


def read_id3_tag_bytes(path: Path) -> bytes:
    """只读 ID3v2 头 + 声明标签（有界）；无标签只读头 10 字节。

    TS 核只走标签帧、音频帧不读；有界读与全量读裁定等价
    （标签超上限时尾帧截断不赋值，同 TS 截断口径）。Exact
    judged path and regular files only: evil PathLike read
    arbitrary files, directories leaked IsADirectoryError
    and a FIFO would block the open forever (b).
    """
    judged = audio_path_or_raise(path)
    flags = os.O_RDONLY | getattr(os, "O_NONBLOCK", 0)
    try:
        fd = os.open(judged, flags)
    except OSError as exc:
        raise ValueError("audio file is not readable") from exc
    try:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            raise ValueError("audio file is not readable")
        with os.fdopen(fd, "rb") as fh:
            fd = -1
            head = fh.read(10)
            if len(head) < 10 or head[:3] != b"ID3":
                return head
            size = 0
            for byte in head[6:10]:
                size = (size << 7) | (byte & 0x7F)
            want = min(size, MAX_ID3_TAG_BYTES - 10)
            return head + fh.read(want)
    finally:
        if fd >= 0:
            os.close(fd)


# --- playlist contract本体 (playlist-check 20261227) ---
# The music-playlists judgement adapter still stringified evil /
# secret space ids into the IPC envelope, accepted evil method /
# params hooks with secret-shaped and unbounded values, forged
# ok/result through evil mapping hooks, echoed transport/sidecar
# exception text and crashed on non-mapping outcomes. Shape
# judgement delegates to failure_value; secret/bidi scan is the
# session_value authority above (_bad_text), no second copy.

MAX_PLAYLISTS_PER_SPACE = 10_000
MAX_TRACKS_PER_PLAYLIST = 10_000


def playlist_space_or_none(value: Any) -> str | None:
    """Bounded exact Space token; garbage/secret reads None."""
    from src.common.failure_value import failure_space_or_none

    space = failure_space_or_none(value)
    if space is None or _bad_text(space):
        return None
    # Reserved placeholders rode as a real Space (c).
    from src.common.session_value import session_id_or_none

    if session_id_or_none(space, MAX_AUDIO_ID_CHARS) is None \
            or _namespace_identity(space) \
            or _ads_or_double_dot(space):
        return None
    return space


def playlist_method_or_none(value: Any, methods: Any) -> str | None:
    from src.common.failure_value import failure_method_or_none

    return failure_method_or_none(value, methods)


def playlist_params_or_none(value: Any) -> dict | None:
    """Exact-dict params, secret-named keys dropped by the
    failure authority; secret-shaped/bidi values under benign
    keys and unbounded shapes fail closed (legit playlist facts
    are phase/lengths/booleans/position only)."""
    from types import MappingProxyType

    from src.common.failure_value import failure_params_or_none

    if value is not None and type(value) not in (dict, MappingProxyType):
        return None
    # Secret-named keys must refuse, not silently drop, here:
    # the emitted facts never carry one.
    if type(value) is dict:
        for key in dict.keys(value):
            if type(key) is not str or _bad_text(key):
                return None
    cleaned = failure_params_or_none(value, strict=True)
    if cleaned is None:
        return None
    if type(value) is dict and set(cleaned) != set(value):
        return None
    stack: list[Any] = [cleaned]
    seen = 0
    while stack:
        seen += 1
        if seen > 10_000:
            return None
        item = stack.pop()
        if type(item) is str:
            if len(item) > 4096 or _bad_text(item):
                return None
        elif type(item) is dict:
            from src.common.auth_value import _sensitive_key

            folded = [key.casefold() for key in item
                      if type(key) is str]
            if len(folded) != len(set(folded)):
                return None
            for key, sub in item.items():
                # A length/count fact is not the sensitive
                # value (name_len: 4, ci45); a string under
                # such a key still refuses.
                if type(key) is str and (_bad_text(key)
                                         or (_sensitive_key(key)
                                             and not (
                                                 key.casefold().endswith(
                                                     ("_len", "_count"))
                                                 and type(sub) is int))):
                    return None
                if type(sub) is float:
                    # -0.0 was a second zero in params (d).
                    item[key] = sub + 0.0
                stack.append(sub)
        elif type(item) is list:
            for index, sub in enumerate(item):
                if type(sub) is float:
                    item[index] = sub + 0.0
                stack.append(sub)
    return cleaned


def playlist_error_parts(error: Any) -> dict:
    """Judged refusal parts; secret/bidi text reads neutral."""
    from src.common.failure_value import failure_error_parts

    if type(error) is not dict:
        return {"name": "Error",
                "message": "music playlists core refused",
                "reason": None, "params": {}}
    parts = failure_error_parts(error)
    if _bad_text(parts["name"]):
        parts["name"] = "Error"
    if _bad_text(parts["message"]) or \
            parts["message"] == "model failure core refused":
        parts["message"] = "music playlists core refused"
    if parts["reason"] and _bad_text(parts["reason"]):
        parts["reason"] = None
    params = playlist_params_or_none(parts["params"])
    parts["params"] = params if params is not None else {}
    return parts


def _exact_envelope_keys(value: dict, expected: frozenset) -> bool:
    # envelope-check-c: set(value) ran evil str-subclass
    # eq hooks; exact str keys first, hooks never run.
    keys = list(dict.keys(value))
    return all(type(k) is str for k in keys) \
        and set(keys) == expected


def playlist_envelope_or_none(value: Any) -> dict | None:
    """Exact response envelope; evil mapping hooks never run.

    envelope-check-c: the result/error was a live alias the
    caller could refill after judgement; bounded plain copy
    delegates to the audit envelope authority.
    """
    if type(value) is not dict:
        return None
    from src.common.audit_value import _plain_copy_or_none
    # exact keys before any dict.get: a hash-colliding evil
    # key would run its eq hook on lookup.
    if _exact_envelope_keys(value, frozenset({"ok", "result"})):
        if dict.get(value, "ok") is not True:
            return None
        ok, result = _plain_copy_or_none(dict.get(value, "result"))
        return {"ok": True, "result": result} if ok else None
    if _exact_envelope_keys(value, frozenset({"ok", "error"})):
        if dict.get(value, "ok") is not False:
            return None
        ok, error = _plain_copy_or_none(dict.get(value, "error"))
        return {"ok": False, "error": error} if ok else None
    return None


def playlist_outcome_or_none(value: Any) -> dict | None:
    """Exact sidecar outcome envelope; hooks never run."""
    if type(value) is not dict or not _exact_envelope_keys(
            value, frozenset({"outcome"})):
        return None
    from src.common.audit_value import _plain_copy_or_none
    ok, outcome = _plain_copy_or_none(dict.get(value, "outcome"))
    return {"outcome": outcome} if ok else None


def playlist_exception_name(exc: Any) -> str:
    """Bounded identifier type name; secret-shaped reads neutral."""
    import re

    name = getattr(type(exc), "__name__", None)
    if type(name) is not str or len(name) > 128 \
            or re.fullmatch(r"[A-Za-z_][A-Za-z0-9_.]*", name) is None \
            or _bad_text(name):
        return "Error"
    return name


def playlist_refusal_parts_or_none(exc: Any) -> dict | None:
    """Sidecar refusal from stored fields only: a message
    property hook / evil str / unbounded text never crosses."""
    import re

    message = None
    stored = getattr(exc, "__dict__", None)
    if type(stored) is dict:
        candidate = dict.get(stored, "message")
        if type(candidate) is str:
            message = candidate
    if message is None:
        args = getattr(exc, "args", None)
        if type(args) is tuple and len(args) == 1 \
                and type(args[0]) is str:
            message = args[0]
    if message is None or len(message) > 4096:
        return None
    match = re.match(r"^(\w+)(?:\[([^\]]+)\])?: (.*)$",
                     message, re.S)
    if not match or match.group(1) != "MusicPlaylistsCoreError":
        return None
    return playlist_error_parts({
        "name": "MusicPlaylistsCoreError",
        "reason": match.group(2),
        "message": match.group(3),
    })
