"""说话人分离：sherpa-onnx ``OfflineSpeakerDiarization`` 唯一权威。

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
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from src.common.engines import EngineUnavailableError, data_dir
from src.voice.stt import MAX_AUDIO_BYTES, TranscriptSegment

SEGMENTATION_ENV = "JARVIS_DIARIZATION_SEGMENTATION_MODEL"
EMBEDDING_ENV = "JARVIS_DIARIZATION_EMBEDDING_MODEL"

_HINT = (
    "说话人分离模型还没放好：把 pyannote 分割模型与说话人嵌入模型"
    "（ONNX）放到数据目录 voice/models/ 下，并用环境变量 "
    f"{SEGMENTATION_ENV} / {EMBEDDING_ENV} 分别指向两个文件，"
    "重启后即可用。模型文件不随安装包带走。"
)


@dataclass(frozen=True)
class SpeakerTurn:
    """一段说话人轮次（秒 + 说话人编号，模型真实输出）。"""

    start: float
    end: float
    speaker: int


def _model_path(env_name: str, default_name: str) -> Optional[Path]:
    configured = (os.environ.get(env_name) or "").strip()
    if configured:
        path = Path(configured)
        return path if path.is_file() and path.stat().st_size > 0 else None
    candidate = data_dir() / "voice" / "models" / default_name
    return candidate if candidate.is_file() and candidate.stat().st_size > 0 else None


def segmentation_model_path() -> Optional[Path]:
    return _model_path(SEGMENTATION_ENV, "diarization-segmentation.onnx")


def embedding_model_path() -> Optional[Path]:
    return _model_path(EMBEDDING_ENV, "diarization-embedding.onnx")


def _sherpa_available() -> bool:
    try:
        import sherpa_onnx  # noqa: F401
    except Exception:
        return False
    return hasattr(sherpa_onnx, "OfflineSpeakerDiarization")


def diarization_status() -> dict:
    """分离可用状态（不触发任何下载/加载）。"""
    engine = _sherpa_available()
    seg = segmentation_model_path()
    emb = embedding_model_path()
    available = bool(engine and seg and emb)
    return {
        "available": available,
        "engine": "sherpa-onnx" if engine else None,
        "segmentation_model_ready": seg is not None,
        "embedding_model_ready": emb is not None,
        "install_hint": "" if available else _HINT,
        "note": (
            "说话人分离离线本机跑，录音不送上云。"
            if available
            else "说话人分离模型还没放好，当前不可用（不猜说话人）。"
        ),
    }


def diarize_audio(data: bytes, num_speakers: int = -1) -> tuple:
    """录音字节 -> SpeakerTurn 元组（按开始时间排序）。

    ``num_speakers=-1`` 表示由模型自动判定人数；正整数为已知人数。
    """
    if not data:
        raise ValueError("录音是空的，请重新录一段再发。")
    if len(data) > MAX_AUDIO_BYTES:
        raise ValueError(
            f"录音太大（{len(data) // (1024 * 1024)}MB），单条上限 25MB，请分段发。"
        )
    if num_speakers == 0 or num_speakers < -1:
        raise ValueError("说话人数必须是 -1（自动）或正整数。")
    status = diarization_status()
    if not status["available"]:
        raise EngineUnavailableError(
            "说话人分离还没装好，无法区分是谁在说话。", _HINT
        )
    import sherpa_onnx

    from src.voice.audio_decode import decode_to_16k_mono

    samples = decode_to_16k_mono(data)
    config = sherpa_onnx.OfflineSpeakerDiarizationConfig(
        segmentation=sherpa_onnx.OfflineSpeakerSegmentationModelConfig(
            pyannote=sherpa_onnx.OfflineSpeakerSegmentationPyannoteModelConfig(
                model=str(segmentation_model_path())
            )
        ),
        embedding=sherpa_onnx.SpeakerEmbeddingExtractorConfig(
            model=str(embedding_model_path())
        ),
        clustering=sherpa_onnx.FastClusteringConfig(num_clusters=num_speakers),
    )
    diarizer = sherpa_onnx.OfflineSpeakerDiarization(config)
    result = diarizer.process(samples)
    turns = [
        SpeakerTurn(
            start=float(seg.start), end=float(seg.end), speaker=int(seg.speaker)
        )
        for seg in result.sort_by_start_time()
        if float(seg.end) > float(seg.start)
    ]
    return tuple(turns)


def assign_speakers(segments, turns) -> tuple:
    """把分离轮次对齐到转写段：按时间重叠最大者归属。

    无重叠的段 ``speaker`` 保持 ``None``（诚实未知，不猜）。
    """
    assigned = []
    for seg in segments or []:
        best_speaker: Optional[int] = None
        best_overlap = 0.0
        for turn in turns or []:
            overlap = min(seg.end, turn.end) - max(seg.start, turn.start)
            if overlap > best_overlap:
                best_overlap = overlap
                best_speaker = turn.speaker
        assigned.append(
            TranscriptSegment(
                start=seg.start, end=seg.end, text=seg.text,
                speaker=best_speaker,
            )
        )
    return tuple(assigned)
