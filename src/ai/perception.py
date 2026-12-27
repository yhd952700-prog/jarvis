"""
Perception / PerceptionObservation / World Model for Jarvis AI OS (MASTER-SPEC 29-31).

§29 Perception ("ADA eyes"): turns Vision/Image/Video/Audio/Document/Browser/Screen
    input into a uniform understanding signal.
§30 PerceptionObservation Model: one uniform output record for every perception.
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
from src.common import perception_value as _pv
from src.common import vision_value as _vv
from src.common import worldmodel_value as _wm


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
class PerceptionObservation:
    """§30 PerceptionObservation Model - uniform output of every Perceiver.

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

    def __post_init__(self) -> None:
        # Direct-construction shapes judged (vision-check):
        # containers never repr-ride into id/source/state,
        # confidence is a real number in [0, 1], attributes /
        # relations / provenance are bounded deep copies.
        # Identity never truncates: distinct overlong ids/entities
        # previously merged by sharing a 128-char prefix.
        self.id = _wm.name_or_none(
            self.id, _vv.MAX_LABEL_CHARS) or str(uuid.uuid4())
        self.source = _vv.modality_or_none(self.source) or "unknown"
        self.timestamp = _pv.timestamp_or_now(self.timestamp)
        self.entity = _wm.entity_or_none(self.entity)
        self.attributes = _vv.dict_or_empty(self.attributes)
        self.relations = _wm.relations_or_empty(self.relations)
        self.state = _pv.state_or_new(self.state)
        self.confidence = _vv.confidence_or_zero(self.confidence)
        self.provenance = _vv.dict_or_empty(self.provenance)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "source": self.source,
            "timestamp": self.timestamp.isoformat(),
            "entity": self.entity,
            "attributes": _vv.deep_copy(self.attributes),
            "relations": _vv.deep_copy(self.relations),
            "state": self.state,
            "confidence": self.confidence,
            "provenance": _vv.deep_copy(self.provenance),
        }


class Perceiver(ABC):
    """§29 Perceiver base class. Subclasses implement perceive()."""

    modality: str = "base"

    @abstractmethod
    def perceive(self, data: Any) -> PerceptionObservation:
        """Turn raw modality input into a single PerceptionObservation."""
        ...


class TextPerceiver(Perceiver):
    """Real, deterministic perceiver for text / document input.

    Extracts reproducible attributes (char/word counts, keyword hit counts)
    and never guesses at meaning beyond what is literally present.
    """

    modality = "text"

    def __init__(self, keywords: Optional[List[str]] = None):
        # Bare string is one keyword; garbage entries skipped
        # (vision_value authority), lower-cased once.
        self.keywords: List[str] = _vv.keywords_or_empty(keywords)

    @observe("text_perceiver.perceive")
    @audited("p11.perception.perceive", module="src.ai.perception")
    def perceive(self, data: Any) -> PerceptionObservation:
        # Non-text reads empty, never a repr that reads UNDERSTOOD.
        text = _vv.text_or_empty(data)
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
        verdict = _pv.verdict_or_raise(_judge("text", {
            "word_count": word_count,
            "keyword_hits": [keyword_hits[kw] for kw in self.keywords],
        }), ("entity_index", "state", "confidence"))
        entity_index = _pv.verdict_index(verdict["entity_index"])
        entity = (self.keywords[entity_index]
                  if isinstance(entity_index, int)
                  and 0 <= entity_index < len(self.keywords)
                  else "text")
        state = _pv.verdict_state(verdict["state"])
        confidence = _pv.verdict_confidence(verdict["confidence"])

        return PerceptionObservation(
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
    Per §158 we must not fake comprehension: the returned PerceptionObservation carries
    state="NOT_IMPLEMENTED" and confidence=0.0 and an empty understanding.
    """

    def __init__(self, modality: str):
        self.modality = _vv.modality_or_none(modality) or "unknown"

    @observe("stub_perceiver.perceive")
    def perceive(self, data: Any) -> PerceptionObservation:
        verdict = _pv.verdict_or_raise(_judge("stub", {}),
                                       ("entity_kind", "state",
                                        "confidence"))
        return PerceptionObservation(
            id=str(uuid.uuid4()),
            source=self.modality,
            timestamp=datetime.now(timezone.utc),
            entity=_vv.label_or_empty(verdict["entity_kind"]) or None,
            attributes={},
            relations=[],
            state=_pv.verdict_state(verdict["state"]),
            confidence=_pv.verdict_confidence(verdict["confidence"]),
            provenance={
                "modality": self.modality,
                "perceiver": "StubPerceiver",
                "note": "modality understanding not implemented; no fabrication",
            },
        )


class WorldModel:
    """§31 World Model - a verifiable, queryable model of world state.

    Maintains entities, relationships and a chronological event log of every
    PerceptionObservation that has been applied. apply() is idempotent per-entity for
    attributes (latest overwrite) so the model reflects current state.
    """

    def __init__(self) -> None:
        self._entities: Dict[str, Dict[str, Any]] = {}
        self._relationships: List[Dict[str, Any]] = []
        self._events: List[PerceptionObservation] = []

    @observe("world_model.apply")
    def apply(self, observation: PerceptionObservation) -> None:
        """Ingest an PerceptionObservation: upsert its entity + record its relations."""
        if not isinstance(observation, PerceptionObservation):
            raise ValueError("WorldModel.apply 只收 PerceptionObservation")
        # Snapshot re-judged at apply: fields mutated after
        # construction are judged again, and mutating the
        # caller's object after apply cannot rewrite the log
        # (the live object was previously stored).
        snapshot = PerceptionObservation(
            id=observation.id, source=observation.source,
            timestamp=observation.timestamp,
            entity=observation.entity,
            attributes=observation.attributes,
            relations=observation.relations,
            state=observation.state,
            confidence=observation.confidence,
            provenance=observation.provenance)
        if any(obs.id == snapshot.id for obs in self._events):
            return  # re-applying one observation is a no-op
        entity = snapshot.entity
        attributes = snapshot.attributes
        relations = snapshot.relations
        # UTC-normalised by construction: lexical compare is
        # chronological (a +08:00 stamp previously won lexically
        # over the same UTC instant).
        last_seen = snapshot.timestamp.isoformat()
        self._events.append(snapshot)
        if len(self._events) > _vv.MAX_EVENTS:
            del self._events[:len(self._events) - _vv.MAX_EVENTS]

        if entity is not None:
            ent = self._entities.pop(entity, None)
            if ent is None:
                ent = {"id": entity, "attributes": {},
                       "last_seen": None}
            ent["attributes"].update(_vv.deep_copy(attributes))
            if (ent["last_seen"] is None
                    or last_seen > ent["last_seen"]):
                ent["last_seen"] = last_seen
            self._entities[entity] = ent
            while len(self._entities) > _vv.MAX_EVENTS:
                self._entities.pop(next(iter(self._entities)))

        for rel in relations:
            recorded = dict(rel)
            # Stamp, never setdefault: a forged pre-set source
            # previously survived into the model.
            recorded["source_observation"] = snapshot.id
            if recorded not in self._relationships:
                self._relationships.append(recorded)
        if len(self._relationships) > _vv.MAX_EVENTS:
            del self._relationships[
                :len(self._relationships) - _vv.MAX_EVENTS]

    def entities(self) -> List[Dict[str, Any]]:
        return [_vv.deep_copy(v) for v in self._entities.values()]

    def relationships(self) -> List[Dict[str, Any]]:
        return [_vv.deep_copy(r) for r in self._relationships]

    def events(self) -> List[PerceptionObservation]:
        # Copies: mutating a returned event never rewrites
        # the model's own log.
        return [PerceptionObservation(
            id=obs.id, source=obs.source, timestamp=obs.timestamp,
            entity=obs.entity,
            attributes=_vv.deep_copy(obs.attributes),
            relations=_vv.deep_copy(obs.relations),
            state=obs.state, confidence=obs.confidence,
            provenance=_vv.deep_copy(obs.provenance))
            for obs in self._events]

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

def _unavailable(modality: str, perceiver: str, exc: Exception) -> PerceptionObservation:
    return PerceptionObservation(
        id=str(uuid.uuid4()), source=modality,
        timestamp=datetime.now(timezone.utc), entity=None,
        attributes={"error": _vv.label_or_empty(str(exc), 500)},
        relations=[],
        state="ENGINE_UNAVAILABLE", confidence=0.0,
        provenance={"modality": modality, "perceiver": perceiver,
                    "note": "engine unavailable; no fabrication"})


def _ocr_observation(modality: str, perceiver: str, data: bytes,
                     filename: str) -> PerceptionObservation:
    from src.common.engines import EngineUnavailableError
    from src.ocr import ocr_image_bytes
    try:
        result = ocr_image_bytes(data, filename)
    except (EngineUnavailableError, ValueError) as exc:
        # Bad/empty image is this source's honest unavailable,
        # never a crash that kills the whole batch.
        return _unavailable(modality, perceiver, exc)
    lines = [{"text": ln.text, "confidence": ln.confidence,
              "box": list(ln.box) if ln.box else None}
             for ln in result.lines]
    verdict = _pv.verdict_or_raise(_judge("ocr", {
        "has_text": bool(result.text),
        "confidences": [_num_fact(ln.confidence)
                        for ln in result.lines],
    }), ("entity_kind", "state", "confidence"))
    return PerceptionObservation(
        id=str(uuid.uuid4()), source=modality,
        timestamp=datetime.now(timezone.utc),
        entity=_vv.label_or_empty(verdict["entity_kind"]) or None,
        attributes={"text": result.text, "lines": lines,
                    "line_count": len(lines), "engine": result.engine,
                    "needs_review": result.needs_review,
                    "privacy": result.privacy},
        relations=[],
        state=_pv.verdict_state(verdict["state"]),
        confidence=_pv.verdict_confidence(
            _fact_number(verdict["confidence"])
            if isinstance(verdict["confidence"], dict)
            else verdict["confidence"]),
        provenance={"modality": modality, "perceiver": perceiver,
                    "engine": result.engine})


class ImagePerceiver(Perceiver):
    """图片理解：OCR 读字（唯一权威 src.ocr，含隐私遮蔽）。"""
    modality = "image"

    @observe("image_perceiver.perceive")
    @audited("p11.perception.perceive", module="src.ai.perception")
    def perceive(self, data: Any) -> PerceptionObservation:
        raw = _vv.bytes_or_none(data)
        if raw is not None:
            return _ocr_observation("image", "ImagePerceiver",
                                    raw, "image.png")
        return _unavailable("image", "ImagePerceiver",
                            ValueError("图片输入须为字节"))


class ScreenPerceiver(Perceiver):
    """屏幕理解：截图 PNG -> OCR 文字+元素框（坐标供员工定位）。"""
    modality = "screen"

    @observe("screen_perceiver.perceive")
    @audited("p11.perception.perceive", module="src.ai.perception")
    def perceive(self, data: Any) -> PerceptionObservation:
        raw = _vv.bytes_or_none(data)
        if raw is not None:
            return _ocr_observation("screen", "ScreenPerceiver",
                                    raw, "screen.png")
        return _unavailable("screen", "ScreenPerceiver",
                            ValueError("屏幕输入须为截图字节"))


class AudioPerceiver(Perceiver):
    """语音理解：STT 转写（唯一权威 src.voice.stt）。"""
    modality = "audio"

    def __init__(self, language: str = "zh", filename: str = "audio.webm"):
        self.language = _vv.language_or_default(language)
        self.filename = _vv.filename_or_default(filename, "audio.webm")

    @observe("audio_perceiver.perceive")
    @audited("p11.perception.perceive", module="src.ai.perception")
    def perceive(self, data: Any) -> PerceptionObservation:
        from src.common.engines import EngineUnavailableError
        from src.voice.stt import transcribe_audio
        raw = _vv.bytes_or_none(data)
        if raw is None:
            return _unavailable("audio", "AudioPerceiver",
                                ValueError("语音输入须为字节"))
        try:
            result = transcribe_audio(raw, self.filename,
                                      self.language)
        except (EngineUnavailableError, ValueError) as exc:
            return _unavailable("audio", "AudioPerceiver", exc)
        verdict = _pv.verdict_or_raise(
            _judge("audio", {"has_text": bool(result.text)}),
            ("entity_kind", "state", "confidence"))
        return PerceptionObservation(
            id=str(uuid.uuid4()), source="audio",
            timestamp=datetime.now(timezone.utc),
            entity=_vv.label_or_empty(verdict["entity_kind"]) or None,
            attributes={"text": result.text, "language": result.language,
                        "engine": result.engine, "model": result.model},
            relations=[],
            state=_pv.verdict_state(verdict["state"]),
            confidence=_pv.verdict_confidence(verdict["confidence"]),
            provenance={"modality": "audio", "perceiver": "AudioPerceiver",
                        "engine": result.engine, "model": result.model})


class VideoPerceiver(Perceiver):
    """视频理解：PyAV 按间隔抽帧 -> 逐帧 OCR，去重保留首次出现时间。

    只报画面里真读到的字（字幕/标题/屏幕字），不猜画面语义；
    语义理解等视觉模型面另行接通时再加，不在此冒充。
    """
    modality = "video"

    def __init__(self, max_frames: int = 12, filename: str = "video.mp4"):
        # True int only: bool/float/str previously int()-coerced
        # (True read 1 frame, 2.9 truncated, "12" accepted).
        if type(max_frames) is not int:
            raise ValueError("max_frames 须为整数")
        verdict = _pv.verdict_or_raise(_judge("video_clamp", {
            "error": False, "value": max_frames}), ("max_frames",))
        self.max_frames = _pv.verdict_count(verdict["max_frames"])
        self.filename = _vv.filename_or_default(filename, "video.mp4")

    @observe("video_perceiver.perceive")
    @audited("p11.perception.perceive", module="src.ai.perception")
    def perceive(self, data: Any) -> PerceptionObservation:
        from src.common.engines import EngineUnavailableError
        raw = _vv.bytes_or_none(data)
        if raw is None:
            return _unavailable("video", "VideoPerceiver",
                                ValueError("视频输入须为字节"))
        try:
            frames = _extract_video_frames(raw, self.max_frames)
        except (EngineUnavailableError, ValueError) as exc:
            # No video track / no frames: honest unavailable,
            # not a crash that kills the whole batch.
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
        verdict = _pv.verdict_or_raise(
            _judge("video", {"frames": frame_facts}),
            ("timeline", "entity_kind", "frame_count", "state",
             "confidence"))
        timeline = [{"text": group_texts[row["group"]],
                     "first_seen_seconds": _fact_number(row["first_seen"])}
                    for row in verdict["timeline"]]
        return PerceptionObservation(
            id=str(uuid.uuid4()), source="video",
            timestamp=datetime.now(timezone.utc),
            entity=_vv.label_or_empty(verdict["entity_kind"]) or None,
            attributes={"text": "\n".join(t["text"] for t in timeline),
                        "timeline": timeline, "frames": frame_rows,
                        "frame_count": _pv.verdict_count(
                            verdict["frame_count"]),
                        "engine": "pyav+rapidocr", "needs_review": True},
            relations=[],
            state=_pv.verdict_state(verdict["state"]),
            confidence=_pv.verdict_confidence(verdict["confidence"]),
            provenance={"modality": "video", "perceiver": "VideoPerceiver",
                        "engine": "pyav+rapidocr"})


def _extract_video_frames(data: bytes, max_frames: int):
    """PyAV 解码抽帧 -> [(秒, PNG字节)]，均匀采样含首帧。

    形状判定归 media_value/vision_value 唯一权威：data 须真字节
    （64MB 封顶）、max_frames 须真整数（钳 1..60，0/负/bool/
    浮点/字符串拒绝，不再 ZeroDivision/截断）、帧像素封顶。
    解码中途损坏（InvalidData/DecoderNotFound 等 PyAV 异常）
    统一读 ValueError「视频解不开」，不裸崩 perceive、不回吐
    底层错误原文。
    """
    import io as _io
    from src.common.media_value import video_frame_ok, video_max_frames
    raw = _vv.bytes_or_none(data)
    if raw is None:
        raise ValueError("视频输入须为字节。")
    budget = video_max_frames(max_frames)
    if budget is None:
        raise ValueError("max_frames 须为正整数。")
    try:
        import av
    except Exception as exc:
        from src.common.engines import EngineUnavailableError
        raise EngineUnavailableError(
            "视频解码还没装好（PyAV），无法理解视频。") from exc
    try:
        container = av.open(_io.BytesIO(raw))
    except Exception as exc:
        raise ValueError("视频解不开。") from exc
    try:
        stream = next(
            (s for s in container.streams if s.type == "video"), None)
        if stream is None:
            raise ValueError("视频里没有画面轨。")
        try:
            duration = (float(container.duration / 1_000_000)
                        if container.duration else 0.0)
        except Exception:
            duration = 0.0
        if duration != duration or duration in (
                float("inf"), float("-inf")) or duration < 0:
            duration = 0.0
        interval = duration / budget if duration > 0 else 1.0
        frames = []
        next_at = 0.0
        for frame in container.decode(stream):
            ts = float(frame.time) if frame.time is not None else 0.0
            if ts != ts or ts in (float("inf"), float("-inf")) or ts < 0:
                continue
            if ts + 1e-6 < next_at and frames:
                continue
            if not video_frame_ok(frame.width, frame.height):
                raise ValueError("视频画面尺寸不合法或像素太多。")
            img = frame.to_image()
            buf = _io.BytesIO()
            img.save(buf, format="PNG")
            frames.append((round(ts, 3), buf.getvalue()))
            next_at = ts + interval
            if len(frames) >= budget:
                break
    except ValueError:
        raise
    except Exception as exc:
        raise ValueError("视频解不开。") from exc
    finally:
        try:
            container.close()
        except Exception:
            pass
    if not frames:
        raise ValueError("视频解不出画面帧。")
    return frames


_PERCEIVERS = {
    "text": TextPerceiver,
    "image": ImagePerceiver,
    "screen": ScreenPerceiver,
    "audio": AudioPerceiver,
    "video": VideoPerceiver,
}


def _perceiver_verdict(modality: str,
                       has_filename: bool) -> dict[str, Any]:
    return _pv.verdict_or_raise(_judge("perceiver", {
        "is_text": modality == "text",
        "is_image": modality == "image",
        "is_screen": modality == "screen",
        "is_audio": modality == "audio",
        "is_video": modality == "video",
        "has_filename": has_filename,
    }), ("kind", "audio_filename_override"))


def get_perceiver(modality: str) -> Perceiver:
    clean = _vv.modality_or_none(modality) or "unknown"
    kind = _perceiver_verdict(clean, False)["kind"]
    cls = _PERCEIVERS.get(kind)
    return cls() if cls else StubPerceiver(clean)


def perceive_many(items: List[Dict[str, Any]]) -> Dict[str, Any]:
    """员工多信息结合：一次任务吃图/视频/语音/屏幕/文，统一观察集。

    items: [{"modality": "image"|"video"|"audio"|"screen"|"text",
             "data": bytes|str, "filename": 可选}]
    返回各源观察 + 结合文本（按源标注，缺引擎源如实标不可用不编造）。
    """
    if not isinstance(items, (list, tuple)):
        raise ValueError("perceive_many 只收条目列表")
    if len(items) > _vv.MAX_ITEMS:
        raise ValueError(f"一次最多 {_vv.MAX_ITEMS} 项")
    observations = []
    rows = []
    for item in items:
        if not isinstance(item, dict):
            item = {}
        modality = _vv.modality_or_none(item.get("modality")) or "unknown"
        filename = _vv.filename_or_default(item.get("filename"), "")
        verdict = _perceiver_verdict(modality, bool(filename))
        cls = _PERCEIVERS.get(verdict["kind"])
        perceiver = cls() if cls else StubPerceiver(modality)
        if verdict["audio_filename_override"]:
            perceiver = AudioPerceiver(filename=filename)
        obs = perceiver.perceive(item.get("data"))
        observations.append(obs)
        text = _vv.text_or_empty(obs.attributes.get("text"))
        if modality == "text" and not text:
            text = _vv.text_or_empty(item.get("data"))
        rows.append((modality, obs, text))
    combine = _pv.verdict_or_raise(_judge("combine", {"items": [
        {"is_understood": obs.state == "UNDERSTOOD",
         "is_engine_unavailable": obs.state == "ENGINE_UNAVAILABLE",
         "has_text": bool(text)}
        for _modality, obs, text in rows]}),
        ("parts", "understood_count", "total_count", "state"))
    parts = []
    for (modality, _obs, text), part in zip(rows, combine["parts"], strict=True):
        if part == "text":
            parts.append(f"[{modality}] {text}")
        elif part == "unavailable":
            parts.append(f"[{modality}] 引擎未就绪，未识别")
    return {
        "observations": [o.to_dict() for o in observations],
        "combined_text": "\n".join(parts),
        "understood_count": _pv.verdict_count(
            combine["understood_count"]),
        "total_count": _pv.verdict_count(combine["total_count"]),
        "state": _pv.verdict_state(
            combine["state"], frozenset({"PARTIAL"})),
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
    ocr = ocr if isinstance(ocr, dict) else {}
    stt = stt if isinstance(stt, dict) else {}
    verdict = _pv.verdict_or_raise(_judge("status", {
        # Only real True is available; "false" never bool()-reads on.
        "ocr_available": ocr.get("available") is True,
        "stt_available": stt.get("available") is True,
        "stt_model_ready": stt.get("model_ready") is True,
        "video_decoder_available": video_ok,
    }), ("image", "screen", "audio", "video", "text",
         "ready_count", "total_count"))

    def _avail(key: str) -> bool:
        row = verdict.get(key)
        return isinstance(row, dict) and row.get("available") is True

    audio_row = verdict.get("audio")
    video_row = verdict.get("video")
    modalities = {
        "image": {"available": _avail("image"),
                  "engine": _vv.label_or_empty(ocr.get("engine")) or None},
        "screen": {"available": _avail("screen"),
                   "engine": _vv.label_or_empty(ocr.get("engine")) or None},
        "audio": {"available": _avail("audio"),
                  "engine": _vv.label_or_empty(stt.get("engine")) or None,
                  "model_ready": isinstance(audio_row, dict)
                  and audio_row.get("model_ready") is True},
        "video": {"available": _avail("video"),
                  "engine": _vv.label_or_empty(
                      video_row.get("engine_kind"))
                  if isinstance(video_row, dict) else ""},
        "text": {"available": _avail("text"),
                 "engine": "deterministic"},
    }
    return {"modalities": modalities,
            "ready_count": _pv.verdict_count(verdict["ready_count"]),
            "total_count": _pv.verdict_count(verdict["total_count"]),
            "note": "本机识别不送上云；识别结果请核对（needs_review）。"}
