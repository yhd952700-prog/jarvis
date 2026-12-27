"""说话人分离：sherpa-onnx ``OfflineSpeakerDiarization`` 唯一权威。

判定（模型路径 env/默认选取与 is_file/非空门、引擎存在、状态
available/engine/hint/note 选取、diarize 空/大小/人数/可用门序、
轮次 end>start 保留/丢弃、assign 重叠最大首现胜出与无重叠 None）
唯一权威是 TS 核心 ``sidecar/src/diarization-judgement.ts``
（IPC ``voice.diarization``，global_legacy 信封，双引擎第 182 批
A）；本模块旧判定已删，只做适配：按旧序探针提取 typed facts
（门布尔、端点 int/float 精确事实），录音字节/转写原文/模型路径/
env 值本地回填不进 IPC，探针异常按 TS 选定来源旧序本地重抛，
核心不可用 fail-closed 绝不编造说话人。sherpa-onnx 引擎、音频
解码、模型文件数据面留 Python。

与唤醒词/声纹同一引擎（sherpa-onnx，Apache-2.0，随包运行期
依赖），不引入第二套分离实现。分离需要两个模型文件，**不在
代码仓里、也不随包带走**（与 whisper/Kokoro 模型同口径）：

* 分割模型（pyannote segmentation ONNX）：
  ``JARVIS_DIARIZATION_SEGMENTATION_MODEL`` 指向文件；
* 说话人嵌入模型（如 3D-Speaker ERes2Net ONNX）：
  ``JARVIS_DIARIZATION_EMBEDDING_MODEL`` 指向文件。

任一缺失/引擎没装 -> ``EngineUnavailableError``（503 人话 +
放哪里的提示），绝不按停顿猜说话人、绝不编分离结果。
解码走唯一权威 ``src.voice.audio_decode.decode_to_16k_mono``。
"""

from __future__ import annotations

import os
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from src.common.engines import EngineUnavailableError, data_dir
from src.common.voice_shape_value import (
    speaker_index_or_none, turn_bounds_or_raise)
from src.voice.stt import MAX_AUDIO_BYTES, TranscriptSegment

SEGMENTATION_ENV = "JARVIS_DIARIZATION_SEGMENTATION_MODEL"
EMBEDDING_ENV = "JARVIS_DIARIZATION_EMBEDDING_MODEL"

_HINT = (
    "说话人分离模型还没放好：把 pyannote 分割模型与说话人嵌入模型"
    "（ONNX）放到数据目录 voice/models/ 下，并用环境变量 "
    f"{SEGMENTATION_ENV} / {EMBEDDING_ENV} 分别指向两个文件，"
    "重启后即可用。模型文件不随安装包带走。"
)

#: 标准数值端点类型；其余（evil/Decimal/子类）探针留本地。
_STANDARD_NUM = (int, float, bool)


@dataclass(frozen=True)
class SpeakerTurn:
    """一段说话人轮次（秒 + 说话人编号，模型真实输出）。"""

    start: float
    end: float
    speaker: int

    def __post_init__(self) -> None:
        # Direct-construct shape gate (voice-check): garbage
        # bounds/speaker must not ride into assign/subtitles.
        start, end = turn_bounds_or_raise(self.start, self.end)
        speaker = speaker_index_or_none(self.speaker)
        if speaker is None:
            raise ValueError("说话人轮次编号不对。")
        object.__setattr__(self, "start", start)
        object.__setattr__(self, "end", end)
        object.__setattr__(self, "speaker", speaker)


def _judge(method: str, params: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine import diarization_judgement as _core

    return _core.judge(method, params)


def _probe(errors: dict[str, Any], source: str, fn: Callable[[], Any]) -> Any:
    """旧序探针：已有错误则不再探（旧短路序），异常按来源登记。"""
    if errors:
        return None
    try:
        return fn()
    except BaseException as exc:  # noqa: BLE001 - TS selects source
        errors[source] = exc
        return None


def _raise_selected(verdict: dict[str, Any], errors: dict[str, Any]) -> None:
    if verdict.get("action") == "raise":
        raise errors[verdict["source"]]


def _float_repr(value: float) -> str:
    if value != value:
        return "nan"
    if value == float("inf"):
        return "Infinity"
    if value == float("-inf"):
        return "-Infinity"
    return repr(value)


def _num_fact(value: Any) -> str:
    if type(value) is bool:
        return "i:1" if value else "i:0"
    if type(value) is int:
        return f"i:{value}"
    return f"f:{_float_repr(value)}"


def _fact_value(fact: str) -> Any:
    kind, _, rest = fact.partition(":")
    return int(rest) if kind == "i" else float(rest)


def _model_path(env_name: str, default_name: str) -> Path | None:
    errors: dict[str, Any] = {}
    raw = _probe(errors, "env_get", lambda: os.environ.get(env_name))
    chosen = _probe(errors, "env_truthy", lambda: raw or "")
    configured = _probe(errors, "strip", lambda: chosen.strip())
    configured_present = _probe(
        errors, "configured_bool", lambda: bool(configured)) or False
    if configured_present:
        path = _probe(errors, "path", lambda: Path(configured))
    else:
        path = _probe(
            errors, "default_path",
            lambda: data_dir() / "voice" / "models" / default_name)
    is_file_fn = _probe(errors, "is_file_attr", lambda: path.is_file)
    is_file_result = _probe(errors, "is_file_call", lambda: is_file_fn())
    is_file = _probe(
        errors, "is_file_bool", lambda: bool(is_file_result)) or False
    size_positive = False
    if is_file:
        stat_fn = _probe(errors, "stat_attr", lambda: path.stat)
        stat_result = _probe(errors, "stat_call", lambda: stat_fn())
        size = _probe(errors, "st_size", lambda: stat_result.st_size)
        gt_result = _probe(errors, "size_gt", lambda: size > 0)
        size_positive = _probe(
            errors, "size_bool", lambda gt_result=gt_result: bool(gt_result)) or False
    verdict = _judge("model_path", {
        "error_source": next(iter(errors), None),
        "configured_present": configured_present,
        "is_file": is_file,
        "size_positive": size_positive,
    })
    _raise_selected(verdict, errors)
    if verdict.get("action") == "return_none":
        return None
    return path


def segmentation_model_path() -> Path | None:
    return _model_path(SEGMENTATION_ENV, "diarization-segmentation.onnx")


def embedding_model_path() -> Path | None:
    return _model_path(EMBEDDING_ENV, "diarization-embedding.onnx")


def _sherpa_available() -> bool:
    errors: dict[str, Any] = {}
    import_error = False
    sherpa_onnx = None
    try:
        import sherpa_onnx  # noqa: F401
    except Exception:  # noqa: BLE001 - old口径：导入失败即不可用
        import_error = True
    hasattr_result = False
    if not import_error:
        hasattr_result = _probe(
            errors, "hasattr",
            lambda: hasattr(sherpa_onnx, "OfflineSpeakerDiarization")) or False
    verdict = _judge("engine", {
        "error_source": next(iter(errors), None),
        "import_error": import_error,
        "hasattr_result": hasattr_result,
    })
    _raise_selected(verdict, errors)
    return verdict["engine"]


def diarization_status() -> dict:
    """分离可用状态（不触发任何下载/加载）。"""
    errors: dict[str, Any] = {}
    engine = _probe(errors, "engine_call", _sherpa_available)
    seg = _probe(errors, "seg_call", segmentation_model_path)
    emb = _probe(errors, "emb_call", embedding_model_path)
    # 旧 available=bool(engine and seg and emb) 探针序逐字保留，
    # 含 bool() 对结果值的第二次真值探针与 dict 里 engine 再探。
    available_bool = False
    engine_truthy_again = False
    if not errors:
        engine_truthy = _probe(
            errors, "engine_truthy", lambda: bool(engine))
        result_value = None
        if not errors:
            if not engine_truthy:
                result_value = engine
            else:
                seg_truthy = _probe(
                    errors, "seg_truthy", lambda seg=seg: bool(seg))
                if not errors:
                    # and 的最终操作数不探真值，bool() 时才探。
                    result_value = seg if not seg_truthy else emb
        available_bool = _probe(
            errors, "available_bool",
            lambda: bool(result_value)) or False
        engine_truthy_again = _probe(
            errors, "engine_truthy_again",
            lambda: bool(engine)) or False
    verdict = _judge("status", {
        "error_source": next(iter(errors), None),
        "available_bool": available_bool,
        "engine_truthy_again": engine_truthy_again,
        "seg_none": seg is None,
        "emb_none": emb is None,
    })
    _raise_selected(verdict, errors)
    return {
        "available": verdict["available"],
        "engine": verdict["engine"],
        "segmentation_model_ready": verdict["segmentation_model_ready"],
        "embedding_model_ready": verdict["embedding_model_ready"],
        "install_hint": verdict["install_hint"],
        "note": verdict["note"],
    }


def diarize_audio(data: bytes, num_speakers: int = -1) -> tuple:
    """录音字节 -> SpeakerTurn 元组（按开始时间排序）。

    ``num_speakers=-1`` 表示由模型自动判定人数；正整数为已知人数。
    """
    errors: dict[str, Any] = {}
    data_empty = _probe(errors, "data_truthy", lambda: not data) or False
    too_big = False
    num_zero = False
    num_below = False
    if not data_empty:
        data_len = _probe(errors, "len", lambda: len(data))
        gt_result = _probe(
            errors, "too_big_gt", lambda: data_len > MAX_AUDIO_BYTES)
        too_big = _probe(
            errors, "too_big_bool", lambda gt_result=gt_result: bool(gt_result)) or False
    if not data_empty and not too_big:
        # Speech authority first (type-safe, no comparison):
        # float/bool/str/huge counts refuse as raise_num instead
        # of crashing probes or reaching sherpa num_clusters.
        from src.common.speech_value import num_speakers_or_none

        if num_speakers_or_none(num_speakers) is None:
            num_below = True
        else:
            eq_result = _probe(errors, "num_eq", lambda: num_speakers == 0)
            num_zero = _probe(
                errors, "num_eq_bool", lambda: bool(eq_result)) or False
            if not num_zero:
                lt_result = _probe(
                    errors, "num_lt", lambda: num_speakers < -1)
                num_below = _probe(
                    errors, "num_lt_bool",
                    lambda: bool(lt_result)) or False
    verdict = _judge("diarize", {
        "phase": "gate",
        "error_source": next(iter(errors), None),
        "data_empty": data_empty,
        "too_big": too_big,
        "num_zero": num_zero,
        "num_below": num_below,
    })
    _raise_selected(verdict, errors)
    action = verdict.get("action")
    if action == "raise_empty":
        raise ValueError("录音是空的，请重新录一段再发。")
    if action == "raise_too_big":
        raise ValueError(
            f"录音太大（{len(data) // (1024 * 1024)}MB），"
            "单条上限 25MB，请分段发。"
        )
    if action == "raise_num":
        raise ValueError("说话人数必须是 -1（自动）或正整数。")

    errors = {}
    status = _probe(errors, "status_call", diarization_status)
    available_value = _probe(
        errors, "status_subscript", lambda: status["available"])
    available_truthy = _probe(
        errors, "available_bool", lambda: bool(available_value)) or False
    verdict = _judge("diarize", {
        "phase": "available",
        "error_source": next(iter(errors), None),
        "available_truthy": available_truthy,
    })
    _raise_selected(verdict, errors)
    if verdict.get("action") == "raise_unavailable":
        raise EngineUnavailableError(
            "说话人分离还没装好，无法区分是谁在说话。", verdict["install_hint"]
        )

    errors = {}
    sherpa_onnx = None
    decode_to_16k_mono = None
    try:
        import sherpa_onnx  # noqa: F811
    except BaseException as exc:  # noqa: BLE001 - TS selects source
        errors["engine_import"] = exc
    if not errors:
        try:
            from src.voice.audio_decode import decode_to_16k_mono  # noqa: F811
        except BaseException as exc:  # noqa: BLE001
            errors["decode_import"] = exc
    samples = _probe(errors, "decode", lambda: decode_to_16k_mono(data))

    def _build_config():
        return sherpa_onnx.OfflineSpeakerDiarizationConfig(
            segmentation=sherpa_onnx.OfflineSpeakerSegmentationModelConfig(
                pyannote=sherpa_onnx.OfflineSpeakerSegmentationPyannoteModelConfig(
                    model=str(segmentation_model_path())
                )
            ),
            embedding=sherpa_onnx.SpeakerEmbeddingExtractorConfig(
                model=str(embedding_model_path())
            ),
            clustering=sherpa_onnx.FastClusteringConfig(
                num_clusters=num_speakers),
        )

    config = _probe(errors, "config", _build_config)
    diarizer = _probe(
        errors, "diarizer",
        lambda: sherpa_onnx.OfflineSpeakerDiarization(config))
    result = _probe(errors, "process", lambda: diarizer.process(samples))
    sorted_turns = _probe(
        errors, "sort", lambda: result.sort_by_start_time())
    iterator = _probe(errors, "iter", lambda: iter(sorted_turns))
    verdict = _judge("diarize", {
        "phase": "engine",
        "error_source": next(iter(errors), None),
    })
    _raise_selected(verdict, errors)

    turns: list = []
    while True:
        try:
            seg = next(iterator)
        except StopIteration:
            break
        except BaseException as exc:  # noqa: BLE001 - TS selects source
            _judge("turn", {"phase": "condition", "error_source": "next"})
            raise exc
        errors = {}
        end_value = _probe(errors, "end_attr", lambda seg=seg: seg.end)
        end_float = _probe(errors, "end_float", lambda end_value=end_value: float(end_value))
        start_value = _probe(errors, "start_attr", lambda seg=seg: seg.start)
        start_float = _probe(
            errors, "start_float", lambda start_value=start_value: float(start_value))
        verdict = _judge("turn", {
            "phase": "condition",
            "error_source": next(iter(errors), None),
            "end_repr": _float_repr(end_float)
            if end_float is not None else "0",
            "start_repr": _float_repr(start_float)
            if start_float is not None else "0",
        })
        _raise_selected(verdict, errors)
        if verdict.get("action") == "drop":
            continue
        errors = {}
        finish_start_value = _probe(
            errors, "finish_start_attr", lambda seg=seg: seg.start)
        finish_start = _probe(
            errors, "finish_start_float",
            lambda finish_start_value=finish_start_value: float(finish_start_value))
        finish_end_value = _probe(
            errors, "finish_end_attr", lambda seg=seg: seg.end)
        finish_end = _probe(
            errors, "finish_end_float", lambda finish_end_value=finish_end_value: float(finish_end_value))
        speaker_value = _probe(
            errors, "speaker_attr", lambda seg=seg: seg.speaker)
        speaker_int = _probe(
            errors, "speaker_int", lambda speaker_value=speaker_value: int(speaker_value))
        verdict = _judge("turn", {
            "phase": "finish",
            "error_source": next(iter(errors), None),
        })
        _raise_selected(verdict, errors)
        turns.append(SpeakerTurn(
            start=finish_start, end=finish_end, speaker=speaker_int))
    return tuple(turns)


def _iter_probe(value: Any, truthy_source: str, iter_source: str):
    errors: dict[str, Any] = {}
    chosen = _probe(errors, truthy_source, lambda: value or [])
    iterator = _probe(errors, iter_source, lambda: iter(chosen))
    if errors:
        verdict = _judge("assign", {
            "phase": "error",
            "error_source": next(iter(errors)),
        })
        _raise_selected(verdict, errors)
    return iterator


def assign_speakers(segments, turns) -> tuple:
    """把分离轮次对齐到转写段：按时间重叠最大者归属。

    无重叠的段 ``speaker`` 保持 ``None``（诚实未知，不猜）。
    """
    assigned: list = []
    segment_iter = _iter_probe(segments, "segments_truthy", "segments_iter")
    while True:
        try:
            seg = next(segment_iter)
        except StopIteration:
            break
        except BaseException as exc:  # noqa: BLE001 - TS selects source
            _judge("assign", {"phase": "error", "error_source": "segment_next"})
            raise exc
        # Shape gate (voice-check): container text / bool / str
        # bounds must not ride or crash overlap; Decimal/evil
        # numerics keep the TS local-mode path below.
        _seg_text = getattr(seg, "text", None)
        if type(_seg_text) is not str:
            raise ValueError("转写段文本不对。")
        for _field in ("start", "end"):
            _value = getattr(seg, _field, None)
            if type(_value) is bool or isinstance(
                    _value, (str, bytes, dict, list, tuple, set)):
                raise ValueError("转写段时间不对。")
        best_fact = "f:0"
        best_value: Any = 0.0
        best_speaker: int | None = None
        has_best = False
        local_mode = False
        turn_iter = _iter_probe(turns, "turns_truthy", "turns_iter")
        while True:
            try:
                turn = next(turn_iter)
            except StopIteration:
                break
            except BaseException as exc:  # noqa: BLE001
                _judge("assign", {"phase": "error", "error_source": "turn_next"})
                raise exc
            errors: dict[str, Any] = {}
            seg_end = _probe(errors, "seg_end", lambda seg=seg: seg.end)
            turn_end = _probe(errors, "turn_end", lambda turn=turn: turn.end)
            local_needed = local_mode or (
                not errors
                and (type(seg_end) not in _STANDARD_NUM
                     or type(turn_end) not in _STANDARD_NUM))
            min_value = None
            if local_needed:
                min_value = _probe(
                    errors, "overlap_min", lambda seg_end=seg_end, turn_end=turn_end: min(seg_end, turn_end))
            seg_start = _probe(errors, "seg_start", lambda seg=seg: seg.start)
            turn_start = _probe(errors, "turn_start", lambda turn=turn: turn.start)
            if not local_needed and not errors and (
                    type(seg_start) not in _STANDARD_NUM
                    or type(turn_start) not in _STANDARD_NUM):
                local_needed = True
                min_value = _probe(
                    errors, "overlap_min", lambda seg_end=seg_end, turn_end=turn_end: min(seg_end, turn_end))
            improved = False
            local_overlap = None
            if local_needed:
                max_value = _probe(
                    errors, "overlap_max",
                    lambda seg_start=seg_start, turn_start=turn_start: max(seg_start, turn_start))
                local_overlap = _probe(
                    errors, "overlap_sub", lambda min_value=min_value, max_value=max_value: min_value - max_value)
                gt_result = _probe(
                    errors, "overlap_gt",
                    lambda local_overlap=local_overlap, best_value=best_value: local_overlap > best_value)
                improved = _probe(
                    errors, "overlap_gt_bool",
                    lambda gt_result=gt_result: bool(gt_result)) or False
            if errors:
                verdict = _judge("assign", {
                    "phase": "error",
                    "error_source": next(iter(errors)),
                })
                _raise_selected(verdict, errors)
            if local_needed:
                verdict = _judge("assign", {
                    "phase": "turn",
                    "local": True,
                    "improved": improved,
                    "best": best_fact,
                    "overlap": _num_fact(local_overlap)
                    if type(local_overlap) in _STANDARD_NUM else "f:0",
                })
                improved = verdict.get("improved") is True
                if improved:
                    best_value = local_overlap
                    if type(local_overlap) in _STANDARD_NUM:
                        best_fact = _num_fact(local_overlap)
                    else:
                        local_mode = True
            else:
                verdict = _judge("assign", {
                    "phase": "turn",
                    "best": best_fact,
                    "seg_end": _num_fact(seg_end),
                    "turn_end": _num_fact(turn_end),
                    "seg_start": _num_fact(seg_start),
                    "turn_start": _num_fact(turn_start),
                })
                if verdict.get("action") == "raise_overflow":
                    raise OverflowError(
                        "int too large to convert to float")
                improved = verdict.get("improved") is True
                best_fact = verdict["best"]
                if improved:
                    best_value = _fact_value(verdict["overlap"])
            if improved:
                try:
                    speaker_value = turn.speaker
                except BaseException as exc:  # noqa: BLE001
                    _judge("assign", {
                        "phase": "error", "error_source": "speaker"})
                    raise exc
                best_speaker = speaker_index_or_none(speaker_value)
                has_best = True
        errors = {}
        append_start = _probe(errors, "append_start", lambda seg=seg: seg.start)
        append_end = _probe(errors, "append_end", lambda seg=seg: seg.end)
        append_text = _probe(errors, "append_text", lambda seg=seg: seg.text)
        verdict = _judge("assign", {
            "phase": "segment",
            "error_source": next(iter(errors), None),
            "has_best": has_best,
        })
        _raise_selected(verdict, errors)
        assigned.append(TranscriptSegment(
            start=append_start,
            end=append_end,
            text=append_text,
            speaker=best_speaker
            if verdict.get("speaker_source") == "best" else None,
        ))
    return tuple(assigned)
