"""
Perception / Observation / World Model for Jarvis AI OS (MASTER-SPEC 29-31).

§29 Perception ("ADA eyes"): turns Vision/Image/Video/Audio/Document/Browser/Screen
    input into a uniform understanding signal.
§30 Observation Model: one uniform output record for every perception.
§31 World Model: a verifiable, queryable model of world state.

Honesty contract (CODER-CONTRACT / §158 NO FAKE AI):
    Image/screen/audio/video are wired to the real local engines
    (RapidOCR / faster-whisper / PyAV frame OCR, 2026-12-20); a missing
    engine yields state="ENGINE_UNAVAILABLE". Only modalities with no real
    engine yet (e.g. browser) use StubPerceiver NOT_IMPLEMENTED.
    Nothing here fabricates entities, attributes or understanding.
"""

from __future__ import annotations

import re
import uuid
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from .observability import observe
from .audit import audited


def _judge(method: str, params: dict[str, Any]) -> dict[str, Any]:
    """Perception judgement sole authority: TS core
    sidecar/src/perception-judgement.ts (dual134 A,
    IPC perception.judgement, global_legacy
    envelope). Only typed facts cross IPC; raw
    content/keywords/engine names/file names stay
    local. Core unavailable fails closed -- no
    observation verdict is fabricated."""
    from src.dual_engine import perception as contract

    return contract.judge(method, contract.GLOBAL_SPACE, params)


def _num_fact(value: float) -> dict[str, Any]:
    number = float(value)
    if number != number:
        return {"kind": "nan"}
    if number == float("inf"):
        return {"kind": "inf", "sign": 1}
    if number == float("-inf"):
        return {"kind": "inf", "sign": -1}
    if number == 0.0 and str(number).startswith("-"):
        return {"kind": "finite", "value": 0.0, "sign": -1}
    return {"kind": "finite", "value": number}


def _fact_number(fact: dict[str, Any]) -> float:
    if fact.get("kind") == "nan":
        return float("nan")
    if fact.get("kind") == "inf":
        return float("-inf") if fact.get("sign") == -1 else float("inf")
    value = float(fact.get("value") or 0.0)
    if value == 0.0 and fact.get("sign") == -1:
        return -0.0
    return value


@dataclass
class Observation:
    """§30 Observation Model - uniform output of every Perceiver.

    Fields:
        id:           stable observation identifier (UUID)
        source:       modality that produced this observation (text/image/video/...)
        timestamp:    UTC time the observation was created
        entity:       primary entity the observation is about (None if unknown)
        attributes:   structured key/value understanding of the input
        relations:    list of relation dicts {subject, predicate, object, ...}
        state:        processing state, e.g. UNDERSTOOD / EMPTY / NOT_IMPLEMENTED
        confidence:   [0.0, 1.0] model confidence in the understanding
        provenance:   traceability metadata (modality, perceiver, raw refs)
    """

    id: str
    source: str
    timestamp: datetime
    entity: Optional[str]
    attributes: Dict[str, Any] = field(default_factory=dict)
    relations: List[Dict[str, Any]] = field(default_factory=list)
    state: str = "NEW"
    confidence: float = 1.0
    provenance: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "source": self.source,
            "timestamp": self.timestamp.isoformat(),
            "entity": self.entity,
            "attributes": self.attributes,
            "relations": self.relations,
            "state": self.state,
            "confidence": self.confidence,
            "provenance": self.provenance,
        }


class Perceiver(ABC):
    """§29 Perceiver base class. Subclasses implement perceive()."""

    modality: str = "base"

    @abstractmethod
    def perceive(self, data: Any) -> Observation:
        """Turn raw modality input into a single Observation."""
        ...


class TextPerceiver(Perceiver):
    """Real, deterministic perceiver for text / document input.

    Extracts reproducible attributes (char/word counts, keyword hit counts)
    and never guesses at meaning beyond what is literally present.
    """

    modality = "text"

    def __init__(self, keywords: Optional[List[str]] = None):
        # keywords lower-cased once for deterministic, case-insensitive matching
        self.keywords: List[str] = [k.lower() for k in (keywords or [])]

    @observe("text_perceiver.perceive")
    @audited("p11.perception.perceive", module="src.ai.perception")
    def perceive(self, data: Any) -> Observation:
        text = data if isinstance(data, str) else str(data)
        char_count = len(text)
        words = text.split()
        word_count = len(words)

        keyword_hits: Dict[str, int] = {}
        lowered = text.lower()
        for kw in self.keywords:
            keyword_hits[kw] = len(re.findall(re.escape(kw), lowered))

        attributes: Dict[str, Any] = {
            "char_count": char_count,
            "word_count": word_count,
            "keyword_hits": keyword_hits,
        }

        # Entity/state/confidence judgement: TS core
        # (first hit keyword wins, else generic "text"
        # tag; empty input means nothing understood).
        verdict = _judge("text", {
            "word_count": word_count,
            "keyword_hits": [keyword_hits[kw] for kw in self.keywords],
        })
        entity_index = verdict["entity_index"]
        entity = (self.keywords[entity_index]
                  if isinstance(entity_index, int)
                  and 0 <= entity_index < len(self.keywords)
                  else "text")
        state = verdict["state"]
        confidence = float(verdict["confidence"])

        return Observation(
            id=str(uuid.uuid4()),
            source="text",
            timestamp=datetime.now(timezone.utc),
            entity=entity,
            attributes=attributes,
            relations=[],
            state=state,
            confidence=confidence,
            provenance={
                "modality": "text",
                "perceiver": "TextPerceiver",
                "keywords": self.keywords,
            },
        )


class StubPerceiver(Perceiver):
    """Honest placeholder for not-yet-implemented modalities.

    Only modalities without a real engine yet (e.g. browser) land here;
    image/screen/audio/video have real perceivers below.
    Per §158 we must not fake comprehension: the returned Observation carries
    state="NOT_IMPLEMENTED" and confidence=0.0 and an empty understanding.
    """

    def __init__(self, modality: str):
        self.modality = modality

    @observe("stub_perceiver.perceive")
    def perceive(self, data: Any) -> Observation:
        verdict = _judge("stub", {})
        return Observation(
            id=str(uuid.uuid4()),
            source=self.modality,
            timestamp=datetime.now(timezone.utc),
            entity=verdict["entity_kind"],
            attributes={},
            relations=[],
            state=verdict["state"],
            confidence=float(verdict["confidence"]),
            provenance={
                "modality": self.modality,
                "perceiver": "StubPerceiver",
                "note": "modality understanding not implemented; no fabrication",
            },
        )


class WorldModel:
    """§31 World Model - a verifiable, queryable model of world state.

    Maintains entities, relationships and a chronological event log of every
    Observation that has been applied. apply() is idempotent per-entity for
    attributes (latest overwrite) so the model reflects current state.
    """

    def __init__(self) -> None:
        self._entities: Dict[str, Dict[str, Any]] = {}
        self._relationships: List[Dict[str, Any]] = []
        self._events: List[Observation] = []

    @observe("world_model.apply")
    def apply(self, observation: Observation) -> None:
        """Ingest an Observation: upsert its entity + record its relations."""
        self._events.append(observation)

        if observation.entity is not None:
            ent = self._entities.setdefault(
                observation.entity,
                {"id": observation.entity, "attributes": {}, "last_seen": None},
            )
            ent["attributes"].update(observation.attributes)
            ent["last_seen"] = observation.timestamp.isoformat()

        for rel in observation.relations:
            recorded = dict(rel)
            recorded.setdefault("source_observation", observation.id)
            self._relationships.append(recorded)

    def entities(self) -> List[Dict[str, Any]]:
        return [dict(v) for v in self._entities.values()]

    def relationships(self) -> List[Dict[str, Any]]:
        return [dict(r) for r in self._relationships]

    def events(self) -> List[Observation]:
        return list(self._events)

    def state(self) -> Dict[str, Any]:
        return {
            "entity_count": len(self._entities),
            "relationship_count": len(self._relationships),
            "event_count": len(self._events),
            "entities": self.entities(),
            "relationships": self.relationships(),
        }


# ---------------------------------------------------------------------------
# 真多模态感知（2026-12-20 多模态深化线）：员工感知面接通已有真引擎，
# 不再 Stub。图片/屏幕 -> src.ocr RapidOCR 唯一权威（隐私遮蔽在内）；
# 语音 -> src.voice.stt faster-whisper/whisper.cpp；视频 -> PyAV 抽帧
# 逐帧 OCR（PyAV 是解码唯一权威，见 src/voice/audio_decode）。
# 引擎缺失诚实 ENGINE_UNAVAILABLE，绝不编造理解结果。
# ---------------------------------------------------------------------------

def _unavailable(modality: str, perceiver: str, exc: Exception) -> Observation:
    return Observation(
        id=str(uuid.uuid4()), source=modality,
        timestamp=datetime.now(timezone.utc), entity=None,
        attributes={"error": str(exc)}, relations=[],
        state="ENGINE_UNAVAILABLE", confidence=0.0,
        provenance={"modality": modality, "perceiver": perceiver,
                    "note": "engine unavailable; no fabrication"})


def _ocr_observation(modality: str, perceiver: str, data: bytes,
                     filename: str) -> Observation:
    from src.common.engines import EngineUnavailableError
    from src.ocr import ocr_image_bytes
    try:
        result = ocr_image_bytes(data, filename)
    except EngineUnavailableError as exc:
        return _unavailable(modality, perceiver, exc)
    lines = [{"text": ln.text, "confidence": ln.confidence,
              "box": list(ln.box) if ln.box else None}
             for ln in result.lines]
    verdict = _judge("ocr", {
        "has_text": bool(result.text),
        "confidences": [_num_fact(ln.confidence)
                        for ln in result.lines],
    })
    return Observation(
        id=str(uuid.uuid4()), source=modality,
        timestamp=datetime.now(timezone.utc),
        entity=verdict["entity_kind"],
        attributes={"text": result.text, "lines": lines,
                    "line_count": len(lines), "engine": result.engine,
                    "needs_review": result.needs_review,
                    "privacy": result.privacy},
        relations=[],
        state=verdict["state"],
        confidence=_fact_number(verdict["confidence"]),
        provenance={"modality": modality, "perceiver": perceiver,
                    "engine": result.engine})


class ImagePerceiver(Perceiver):
    """图片理解：OCR 读字（唯一权威 src.ocr，含隐私遮蔽）。"""
    modality = "image"

    @observe("image_perceiver.perceive")
    @audited("p11.perception.perceive", module="src.ai.perception")
    def perceive(self, data: Any) -> Observation:
        if isinstance(data, (bytes, bytearray)):
            return _ocr_observation("image", "ImagePerceiver",
                                    bytes(data), "image.png")
        return _unavailable("image", "ImagePerceiver",
                            ValueError("图片输入须为字节"))


class ScreenPerceiver(Perceiver):
    """屏幕理解：截图 PNG -> OCR 文字+元素框（坐标供员工定位）。"""
    modality = "screen"

    @observe("screen_perceiver.perceive")
    @audited("p11.perception.perceive", module="src.ai.perception")
    def perceive(self, data: Any) -> Observation:
        if isinstance(data, (bytes, bytearray)):
            return _ocr_observation("screen", "ScreenPerceiver",
                                    bytes(data), "screen.png")
        return _unavailable("screen", "ScreenPerceiver",
                            ValueError("屏幕输入须为截图字节"))


class AudioPerceiver(Perceiver):
    """语音理解：STT 转写（唯一权威 src.voice.stt）。"""
    modality = "audio"

    def __init__(self, language: str = "zh", filename: str = "audio.webm"):
        self.language = language
        self.filename = filename

    @observe("audio_perceiver.perceive")
    @audited("p11.perception.perceive", module="src.ai.perception")
    def perceive(self, data: Any) -> Observation:
        from src.common.engines import EngineUnavailableError
        from src.voice.stt import transcribe_audio
        if not isinstance(data, (bytes, bytearray)):
            return _unavailable("audio", "AudioPerceiver",
                                ValueError("语音输入须为字节"))
        try:
            result = transcribe_audio(bytes(data), self.filename,
                                      self.language)
        except EngineUnavailableError as exc:
            return _unavailable("audio", "AudioPerceiver", exc)
        verdict = _judge("audio", {"has_text": bool(result.text)})
        return Observation(
            id=str(uuid.uuid4()), source="audio",
            timestamp=datetime.now(timezone.utc),
            entity=verdict["entity_kind"],
            attributes={"text": result.text, "language": result.language,
                        "engine": result.engine, "model": result.model},
            relations=[],
            state=verdict["state"],
            confidence=float(verdict["confidence"]),
            provenance={"modality": "audio", "perceiver": "AudioPerceiver",
                        "engine": result.engine, "model": result.model})


class VideoPerceiver(Perceiver):
    """视频理解：PyAV 按间隔抽帧 -> 逐帧 OCR，去重保留首次出现时间。

    只报画面里真读到的字（字幕/标题/屏幕字），不猜画面语义；
    语义理解等视觉模型面另行接通时再加，不在此冒充。
    """
    modality = "video"

    def __init__(self, max_frames: int = 12, filename: str = "video.mp4"):
        error: Optional[Exception] = None
        value = 0
        try:
            value = int(max_frames)
        except Exception as exc:  # replayed through the core, then raised
            error = exc
        verdict = _judge("video_clamp", {
            "error": error is not None, "value": value})
        if verdict.get("source") == "error":
            raise error  # type: ignore[misc]
        self.max_frames = int(verdict["max_frames"])
        self.filename = filename

    @observe("video_perceiver.perceive")
    @audited("p11.perception.perceive", module="src.ai.perception")
    def perceive(self, data: Any) -> Observation:
        from src.common.engines import EngineUnavailableError
        if not isinstance(data, (bytes, bytearray)):
            return _unavailable("video", "VideoPerceiver",
                                ValueError("视频输入须为字节"))
        try:
            frames = _extract_video_frames(bytes(data), self.max_frames)
        except EngineUnavailableError as exc:
            return _unavailable("video", "VideoPerceiver", exc)
        frame_rows = []
        group_texts: list[str] = []
        group_ids: dict[str, int] = {}
        frame_facts = []
        for ts, png in frames:
            obs = _ocr_observation("video", "VideoPerceiver", png,
                                   "frame.png")
            if obs.state == "ENGINE_UNAVAILABLE":
                return obs
            texts = [ln["text"] for ln in obs.attributes.get("lines", [])]
            frame_rows.append({"at_seconds": ts, "texts": texts})
            groups = []
            for text in texts:
                if text not in group_ids:
                    group_ids[text] = len(group_texts)
                    group_texts.append(text)
                groups.append(group_ids[text])
            frame_facts.append({"at": _num_fact(ts), "groups": groups})
        verdict = _judge("video", {"frames": frame_facts})
        timeline = [{"text": group_texts[row["group"]],
                     "first_seen_seconds": _fact_number(row["first_seen"])}
                    for row in verdict["timeline"]]
        return Observation(
            id=str(uuid.uuid4()), source="video",
            timestamp=datetime.now(timezone.utc),
            entity=verdict["entity_kind"],
            attributes={"text": "\n".join(t["text"] for t in timeline),
                        "timeline": timeline, "frames": frame_rows,
                        "frame_count": verdict["frame_count"],
                        "engine": "pyav+rapidocr", "needs_review": True},
            relations=[],
            state=verdict["state"],
            confidence=float(verdict["confidence"]),
            provenance={"modality": "video", "perceiver": "VideoPerceiver",
                        "engine": "pyav+rapidocr"})


def _extract_video_frames(data: bytes, max_frames: int):
    """PyAV 解码抽帧 -> [(秒, PNG字节)]，均匀采样含首帧。"""
    import io as _io
    try:
        import av
    except Exception as exc:
        from src.common.engines import EngineUnavailableError
        raise EngineUnavailableError(
            "视频解码还没装好（PyAV），无法理解视频。") from exc
    container = av.open(_io.BytesIO(data))
    stream = next((s for s in container.streams if s.type == "video"),
                  None)
    if stream is None:
        raise ValueError("视频里没有画面轨。")
    duration = float(container.duration / 1_000_000) if container.duration else 0.0
    interval = duration / max_frames if duration > 0 else 1.0
    frames = []
    next_at = 0.0
    for frame in container.decode(stream):
        ts = float(frame.time) if frame.time is not None else 0.0
        if ts + 1e-6 < next_at and frames:
            continue
        img = frame.to_image()
        buf = _io.BytesIO()
        img.save(buf, format="PNG")
        frames.append((round(ts, 3), buf.getvalue()))
        next_at = ts + interval
        if len(frames) >= max_frames:
            break
    container.close()
    if not frames:
        raise ValueError("视频解不出画面帧。")
    return frames


_PERCEIVERS = {
    "text": TextPerceiver, "image": ImagePerceiver,
    "screen": ScreenPerceiver, "audio": AudioPerceiver,
    "video": VideoPerceiver,
}


def _perceiver_verdict(modality: str,
                       has_filename: bool) -> dict[str, Any]:
    return _judge("perceiver", {
        "is_text": modality == "text",
        "is_image": modality == "image",
        "is_screen": modality == "screen",
        "is_audio": modality == "audio",
        "is_video": modality == "video",
        "has_filename": has_filename,
    })


def get_perceiver(modality: str) -> Perceiver:
    kind = _perceiver_verdict(modality, False)["kind"]
    cls = _PERCEIVERS.get(kind)
    return cls() if cls else StubPerceiver(modality)


def perceive_many(items: List[Dict[str, Any]]) -> Dict[str, Any]:
    """员工多信息结合：一次任务吃图/视频/语音/屏幕/文，统一观察集。

    items: [{"modality": "image"|"video"|"audio"|"screen"|"text",
             "data": bytes|str, "filename": 可选}]
    返回各源观察 + 结合文本（按源标注，缺引擎源如实标不可用不编造）。
    """
    observations = []
    rows = []
    for item in items:
        modality = str(item.get("modality") or "text")
        verdict = _perceiver_verdict(
            modality, bool(item.get("filename")))
        cls = _PERCEIVERS.get(verdict["kind"])
        perceiver = cls() if cls else StubPerceiver(modality)
        if verdict["audio_filename_override"]:
            perceiver = AudioPerceiver(filename=str(item["filename"]))
        obs = perceiver.perceive(item.get("data"))
        observations.append(obs)
        text = str(obs.attributes.get("text") or "")
        if modality == "text" and not text:
            text = str(item.get("data") or "")
        rows.append((modality, obs, text))
    combine = _judge("combine", {"items": [
        {"is_understood": obs.state == "UNDERSTOOD",
         "is_engine_unavailable": obs.state == "ENGINE_UNAVAILABLE",
         "has_text": bool(text)}
        for _modality, obs, text in rows]})
    parts = []
    for (modality, _obs, text), part in zip(rows, combine["parts"], strict=True):
        if part == "text":
            parts.append(f"[{modality}] {text}")
        elif part == "unavailable":
            parts.append(f"[{modality}] 引擎未就绪，未识别")
    return {
        "observations": [o.to_dict() for o in observations],
        "combined_text": "\n".join(parts),
        "understood_count": combine["understood_count"],
        "total_count": combine["total_count"],
        "state": combine["state"],
    }


def multimodal_status() -> Dict[str, Any]:
    """多模态各引擎真状态（设置状态行/状态端点唯一口径）。"""
    from src.ocr import ocr_status
    from src.voice.stt import stt_status
    try:
        import av  # noqa: F401
        video_ok = True
    except Exception:
        video_ok = False
    ocr = ocr_status()
    stt = stt_status()
    verdict = _judge("status", {
        "ocr_available": bool(ocr.get("available")),
        "stt_available": bool(stt.get("available")),
        "stt_model_ready": bool(stt.get("model_ready")),
        "video_decoder_available": video_ok,
    })
    modalities = {
        "image": {"available": verdict["image"]["available"],
                  "engine": ocr.get("engine")},
        "screen": {"available": verdict["screen"]["available"],
                   "engine": ocr.get("engine")},
        "audio": {"available": verdict["audio"]["available"],
                  "engine": stt.get("engine"),
                  "model_ready": verdict["audio"]["model_ready"]},
        "video": {"available": verdict["video"]["available"],
                  "engine": verdict["video"]["engine_kind"]},
        "text": {"available": verdict["text"]["available"],
                 "engine": "deterministic"},
    }
    return {"modalities": modalities,
            "ready_count": verdict["ready_count"],
            "total_count": verdict["total_count"],
            "note": "本机识别不送上云；识别结果请核对（needs_review）。"}
