"""V2(b)：晨间简报语音播报。

链路：聊天里说「播报简报」→ 本模块生成简报文本、清洗成可朗读文本、
逐段用现有 TTS 供应方合成（后台线程，慢引擎不阻塞聊天）→ 控制台主题层
轮询待播队列、逐段播放（浏览器负责出声）；说「停」→ 服务端状态置
stopped、播放端段间检查即停。引擎没装时如实失败（带安装提示），
绝不假装播报。

朗读清洗/切段判定唯一权威在 TS 核心（双引擎 98A）：
``sidecar/src/briefing-speech.ts``（IPC ``briefing.speech``）。
本模块只提取 typed facts（逐码点类别、max 种类与数值；简报
原文不进 IPC）并按回码本地回填；TTS 合成与播报状态留 Python。
核心不可用抛 RuntimeError fail-closed，绝不本地编造播报文本。
max_chars<1 旧 Python 无限循环，核心回码守卫改抛 ValueError。
"""

from __future__ import annotations

import math
import os
import threading
import time
import uuid
from typing import Any, Callable, Dict, List, Optional

_MAX_CHUNK_CHARS = 120
_TTL_SECONDS = 30 * 60


def _briefing_max_in_flight() -> int:
    # 合成线程准入上限：TTS 是重活，裸线程一播报一条无上限
    # （探针 20 账号全准入、零拒绝，引擎挂死即无限累积）。
    raw = (os.environ.get("JARVIS_BRIEFING_MAX_IN_FLIGHT")
           or "").strip()
    try:
        value = int(raw) if raw else 4
    except ValueError:
        value = 4
    return max(1, min(64, value))


# Per-codepoint classes for the TS core; the briefing text
# itself never crosses IPC, kept indices map back locally.

_CLASS_OF = {
    "\n": 2, "[": 3, "]": 4, "(": 5, ")": 6, "#": 7, ">": 8,
    "*": 9, "`": 10, "_": 11, "~": 12, "-": 13, "•": 14, "·": 15,
    ".": 17, "、": 18, "h": 19, "t": 20, "p": 21, "s": 22,
    ":": 23, "/": 24,
    "。": 25, "！": 25, "？": 25, "；": 25, "…": 25,
}


def _classes(value: str) -> list[int]:
    out = []
    for ch in value:
        cls = _CLASS_OF.get(ch)
        if cls is None:
            if ch.isspace():
                cls = 1
            elif ch.isdecimal():
                cls = 16
            else:
                cls = 0
        out.append(cls)
    return out


def _max_facts(max_chars: Any) -> tuple[str, str, str]:
    if isinstance(max_chars, bool):
        return "int", str(int(max_chars)), "bool"
    if isinstance(max_chars, int):
        return "int", str(max_chars), "int"
    if isinstance(max_chars, float):
        if math.isnan(max_chars):
            return "float", "nan", "float"
        if math.isinf(max_chars):
            return "float", "inf" if max_chars > 0 else "-inf", "float"
        return "float", repr(max_chars), "float"
    return "other", "", type(max_chars).__name__


def _call(method: str, params: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine import briefing_speech as _core

    try:
        verdict = _core.default_client().call(
            method, _core.GLOBAL_SPACE, params)
    except Exception as exc:
        raise RuntimeError(
            f"briefing speech core unavailable: {exc}") from exc
    if not isinstance(verdict, dict):
        raise RuntimeError("briefing speech core unavailable: bad verdict")
    return verdict


def _refill(value: str, units: Any) -> str:
    # brief-check: tampered verdict units crashed (IndexError /
    # TypeError) or wrapped negatives; judged fail-closed.
    from src.common.brief_value import judged_brief_units

    judged = judged_brief_units(units, len(value))
    if judged is None:
        raise RuntimeError(
            "briefing speech core unavailable: bad verdict")
    return "".join(
        " " if unit == -1 else value[unit] for unit in judged)


def speech_text(raw: str) -> str:
    """把简报的 Markdown 文本清洗成适合朗读的纯文本。"""
    # brief-check: container raw stringified (secret included)
    # for speech; only real text is spoken, garbage reads empty.
    value = raw if isinstance(raw, str) else ""
    verdict = _call("clean", {"classes": _classes(value)})
    if "units" not in verdict:
        raise RuntimeError("briefing speech core unavailable: bad verdict")
    return _refill(value, verdict["units"])


def split_speech_chunks(text: str, max_chars: int = _MAX_CHUNK_CHARS) -> list[str]:
    """按句末标点切段，每段不超过 max_chars（长句硬切）。"""
    value = text if isinstance(text, str) else ""
    max_kind, max_text, max_type = _max_facts(max_chars)
    verdict = _call("split", {
        "classes": _classes(value),
        "max_kind": max_kind,
        "max_text": max_text,
        "max_type": max_type,
    })
    if "chunks" not in verdict:
        raise RuntimeError("briefing speech core unavailable: bad verdict")
    error = verdict.get("error")
    if error == "max_compare":
        raise TypeError(
            "'>' not supported between instances of "
            f"'int' and '{max_type}'")
    if error == "slice_type":
        raise TypeError(
            "slice indices must be integers or None or have "
            "an __index__ method")
    if error == "max_nonpositive":
        raise ValueError("max_chars must be >= 1")
    chunks = verdict["chunks"]
    if not isinstance(chunks, list):
        raise RuntimeError(
            "briefing speech core unavailable: bad verdict")
    return [_refill(value, units) for units in chunks]


class _Broadcast:
    def __init__(self, broadcast_id: str, owner: str, text: str, chunks: List[str]):
        self.id = broadcast_id
        self.owner = owner
        self.text = text
        self.chunks = chunks
        self.audio: List[Optional[bytes]] = [None] * len(chunks)
        self.status = "preparing"  # preparing | ready | stopped | failed
        self.error = ""
        self.created_at = time.time()
        self.engine = ""


class BriefingSpeechService:
    """每账号一份待播状态；合成在后台线程，播放由前端逐段拉取。"""

    def __init__(
        self,
        *,
        briefing_builder: Optional[Callable[[str], str]] = None,
        synthesizer: Optional[Callable[[str], Any]] = None,
    ) -> None:
        self._briefing_builder = briefing_builder
        self._synthesizer = synthesizer
        self._lock = threading.Lock()
        self._by_owner: Dict[str, _Broadcast] = {}
        self._in_flight = 0

    # -- 依赖（可注入，测试用假引擎） ------------------------------------
    def _build_text(self, owner: str) -> str:
        if self._briefing_builder is not None:
            return self._briefing_builder(owner)
        from src.tasks.briefing import build_morning_briefing

        return build_morning_briefing(owner)

    def _synth(self, text: str) -> Any:
        if self._synthesizer is not None:
            return self._synthesizer(text)
        from src.voice.providers import get_tts_provider

        return get_tts_provider().synthesize(text)

    # -- 对外 -------------------------------------------------------------
    @staticmethod
    def _owner(owner: Any) -> Optional[str]:
        # brief-check: container owner crashed dict lookup /
        # rode as a key; garbage reads no owner, fail-closed.
        from src.common.brief_value import judged_brief_owner

        return judged_brief_owner(owner)

    def start(self, owner: str) -> Dict[str, Any]:
        """生成简报并开始合成；立即返回，合成进度用 status 查。"""
        judged_owner = self._owner(owner)
        if judged_owner is None:
            return {"status": "failed",
                    "error": "简报是空的，没有可播报的内容。"}
        owner = judged_owner
        # 准入先于建简报/碰旧播报：满员快速失败 briefing_busy，
        # 旧播报原样保留，绝不先停旧的再发现没槽位。槽位只在
        # 合成线程真结束时释放（stop 只置状态，挂死引擎仍占槽，
        # 反复重启不能绕过上限累积遗弃线程）。
        with self._lock:
            if _briefing_max_in_flight() <= self._in_flight:
                old = self._by_owner.get(owner)
                return {
                    "status": "failed",
                    "error": "简报播报繁忙，稍后再试。",
                    "code": "briefing_busy",
                    "retryable": True,
                    "broadcast_id": old.id if old is not None else "",
                }
            self._in_flight += 1
        try:
            raw = self._build_text(owner)
            chunks = split_speech_chunks(raw)
            if not chunks:
                self._release_slot()
                return {"status": "failed", "error": "简报是空的，没有可播报的内容。"}
            broadcast = _Broadcast(
                uuid.uuid4().hex[:12], owner, speech_text(raw), chunks)
        except BaseException:
            self._release_slot()
            raise
        with self._lock:
            old = self._by_owner.get(owner)
            if old is not None:
                old.status = "stopped"
            self._by_owner[owner] = broadcast
        thread = threading.Thread(
            target=self._synth_all_release, args=(broadcast,),
            daemon=True, name="jarvis-briefing-synth",
        )
        try:
            thread.start()
        except BaseException:
            # 线程没起来不能留永久 preparing：如实失败并放槽。
            broadcast.status = "failed"
            broadcast.error = "简报播报启动失败，稍后再试。"
            self._release_slot()
        return self.status(owner)

    def _release_slot(self) -> None:
        with self._lock:
            self._in_flight = max(0, self._in_flight - 1)

    def _synth_all_release(self, broadcast: _Broadcast) -> None:
        try:
            self._synth_all(broadcast)
        finally:
            self._release_slot()

    def _synth_all(self, broadcast: _Broadcast) -> None:
        try:
            for idx, chunk in enumerate(broadcast.chunks):
                if broadcast.status == "stopped":
                    return
                result = self._synth(chunk)
                broadcast.audio[idx] = result.wav_bytes
                broadcast.engine = getattr(result, "engine", "") or broadcast.engine
            if broadcast.status != "stopped":
                broadcast.status = "ready"
        except Exception as exc:  # noqa: BLE001 - 如实上报，不假装
            from src.voice.session import human_voice_error

            broadcast.status = "failed"
            broadcast.error = human_voice_error(exc, stage="speak")

    def stop(self, owner: str) -> Dict[str, Any]:
        owner = self._owner(owner) or ""
        with self._lock:
            broadcast = self._by_owner.get(owner)
            if broadcast is not None and broadcast.status in ("preparing", "ready"):
                broadcast.status = "stopped"
        return self.status(owner)

    def status(self, owner: str) -> Dict[str, Any]:
        owner = self._owner(owner) or ""
        with self._lock:
            broadcast = self._by_owner.get(owner)
        if broadcast is None:
            return {"status": "idle"}
        ready_chunks = sum(1 for a in broadcast.audio if a)
        return {
            "status": broadcast.status,
            "broadcast_id": broadcast.id,
            "chunks_total": len(broadcast.chunks),
            "chunks_ready": ready_chunks,
            "engine": broadcast.engine,
            "error": broadcast.error,
            "text": broadcast.text,
        }

    def pending(self, owner: str) -> Optional[Dict[str, Any]]:
        """主题层轮询用：有 ready 的待播就返回清单，没有返回 None。"""
        owner = self._owner(owner) or ""
        with self._lock:
            broadcast = self._by_owner.get(owner)
        if broadcast is None or broadcast.status != "ready":
            return None
        return {
            "broadcast_id": broadcast.id,
            "chunks": len(broadcast.chunks),
            "status": broadcast.status,
        }

    def chunk_audio(self, owner: str, broadcast_id: str, index: int) -> Optional[bytes]:
        # brief-check: container owner crashed, garbage index
        # crashed or bool-read another chunk; all judged.
        from src.common.brief_value import judged_brief_index

        owner = self._owner(owner) or ""
        with self._lock:
            broadcast = self._by_owner.get(owner)
        if broadcast is None or broadcast.id != self._owner(broadcast_id):
            return None
        if broadcast.status == "stopped":
            return None
        judged = judged_brief_index(index, len(broadcast.audio))
        return broadcast.audio[judged] if judged is not None else None

    def mark_played(self, owner: str, broadcast_id: str) -> Dict[str, Any]:
        """前端播完（或用户关掉）后回执，避免重复播同一条。"""
        owner = self._owner(owner) or ""
        with self._lock:
            broadcast = self._by_owner.get(owner)
            if broadcast is not None \
                    and broadcast.id == self._owner(broadcast_id):
                broadcast.status = "done"
        return self.status(owner)


_SERVICE: Optional[BriefingSpeechService] = None
_SERVICE_LOCK = threading.Lock()


def get_briefing_speech_service() -> BriefingSpeechService:
    global _SERVICE
    with _SERVICE_LOCK:
        if _SERVICE is None:
            _SERVICE = BriefingSpeechService()
        return _SERVICE
