"""录音字节 -> 16kHz 单声道 float32 样本唯一权威（V3 多模态提前线分片 A）。

判定（引擎缺失拒绝、空录音门、容器打开失败包装、无音轨门、
解码样本硬上限、解码中途 ValueError 直通/其余包装、空样本门、
单/多 chunk 拼接选取）唯一权威是 TS 核心
``sidecar/src/audio-decode-judgement.ts``（IPC
``voice.audio_decode``，global_legacy 信封，双引擎第 183 批
A）；本模块旧判定已删，只做适配：按旧序探针提取 typed facts
（门布尔、音轨/chunk 计数、样本总数精确整数），录音字节与解码
样本本地回填不进 IPC，探针异常按 TS 选定来源旧序本地重抛，
核心不可用 fail-closed 绝不编造样本。PyAV 解码、libswresample
下混/重采样、numpy 拼接数据面留 Python。

此前四份手写实现并存且口径不一：

- ``voice.wake._decode_wav_bytes`` / ``voice.voiceprint._decode_wav``：
  标准库 ``wave`` 解 PCM（只认 8/16/32 位整数，float wav 直接拒），
  非 16k 用 ``numpy.interp`` 线性插值重采样（无抗混叠滤波，
  48k->16k 会把高频折叠进语音带，伤 KWS/声纹特征）；
- ``voice.session.wav_bytes_to_chunks`` / ``voice.stt._transcribe_wav_array``：
  只认 16 位 PCM 的另一份同款手写解码 + 线性插值；
- 非 wav（mp3/m4a/webm/ogg/flac/aac/opus）另有两份逐字相同的
  ``_decode_with_ffmpeg`` 子进程实现，本机没装 ffmpeg 二进制就断
  （Hughes 的 Windows 正是没装的那台）。

唯一权威改走 PyAV（BSD-3-Clause；底层 FFmpeg libavcodec 解码 +
libswresample 下混/重采样，抗混叠）。PyAV 此前已在 voice extra
声明并钉 ``av>=18.1,<19``（AudioResampler options 须 av>=18.1，
faster-whisper 1.2.1 的 metadata_errors 须 av<19，见 pyproject），但
src 零直 import；本片起它随 sherpa-onnx 同理升运行期依赖
（唤醒/声纹是随包正式功能，解码权威必须随包，见 pyproject 注释），
voice extra 不再重复声明。

单出口 fail-closed：PyAV/numpy 缺失报 :class:`EngineUnavailableError`
（503 人话），绝不回退手写解码——回退即第二权威。解不开的录音、
没有音轨、空音频报 ``ValueError`` 人话，调用方原样转给用户。
解码样本数设硬上限，防压缩炸弹把内存撑爆（调用方的字节/时长门
仍各自在位，本上限只兜底）。
"""
from __future__ import annotations

import io
from typing import Any

from src.common.engines import EngineUnavailableError

#: 全语音链统一采样率（KWS / 声纹 / Whisper 都吃 16k 单声道）。
TARGET_SAMPLE_RATE = 16000

#: 解码后样本硬上限（20 分钟 16k 单声道，float32 约 77MB）。
#: 调用方字节门 25MB 下正常录音远低于此；超限即拒，不截断冒充。
MAX_DECODED_SAMPLES = TARGET_SAMPLE_RATE * 20 * 60


class _CoreDown(Exception):
    """TS 核心不可用哨兵：穿过解码包装层原样上抛，fail-closed。"""

    def __init__(self, original: BaseException) -> None:
        super().__init__(str(original))
        self.original = original


def _judge(params: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine import audio_decode_judgement as _core

    return _core.judge("decode", params)


def _judge_in_decode(params: dict[str, Any]) -> dict[str, Any]:
    try:
        return _judge(params)
    except BaseException as exc:  # noqa: BLE001 - core down fails closed
        raise _CoreDown(exc) from exc


def _require_av_numpy() -> tuple:
    try:
        import av
        import numpy as np
    except Exception as exc:  # noqa: BLE001 - 缺引擎如实报 503，不编结果
        verdict = _judge({"phase": "engine", "import_error": True})
        raise EngineUnavailableError(
            verdict["message"], verdict["hint"]
        ) from exc
    _judge({"phase": "engine", "import_error": False})
    return av, np


def _chunk_verdict(total: int) -> dict[str, Any]:
    limit = MAX_DECODED_SAMPLES
    if type(limit) is int and type(total) is int:
        return _judge_in_decode({
            "phase": "chunk",
            "total": f"i:{total}",
            "max": f"i:{limit}",
        })
    # 非标准上限（monkeypatch 异形）：比较探针留本地，TS 选裁定。
    over = total > limit
    return _judge_in_decode({
        "phase": "chunk",
        "local_over": bool(over),
    })


def decode_to_16k_mono(data: bytes) -> Any:
    """任意常见录音字节 -> 16kHz 单声道 float32 样本（[-1, 1]）。

    wav（含 float/24 位/多声道/任意采样率）与 mp3/m4a/webm/ogg/
    flac/aac/opus 等容器统一走 PyAV 解码 + libswresample 下混重采样，
    不再按后缀分路、不再依赖本机 ffmpeg 二进制。
    """
    av, np = _require_av_numpy()
    errors: dict[str, Any] = {}
    try:
        data_empty = not data
    except BaseException as exc:  # noqa: BLE001 - TS selects re-raise
        errors["data_bool"] = exc
        data_empty = False
    verdict = _judge({
        "phase": "empty",
        "error_source": next(iter(errors), None),
        "data_empty": data_empty,
    })
    if verdict.get("action") == "raise":
        raise errors[verdict["source"]]
    if verdict.get("action") == "raise_empty":
        raise ValueError(verdict["message"])
    try:
        container = av.open(io.BytesIO(data))
    except Exception as exc:  # noqa: BLE001 - 坏文件转人话，不漏堆栈
        verdict = _judge({"phase": "open", "error": True})
        raise ValueError(verdict["message"]) from exc
    _judge({"phase": "open", "error": False})
    chunks: list = []
    total = 0
    try:
        errors = {}
        try:
            streams = [s for s in container.streams if s.type == "audio"]
        except BaseException as exc:  # noqa: BLE001 - TS selects re-raise
            errors["streams"] = exc
            streams = []
        verdict = _judge({
            "phase": "streams",
            "error_source": next(iter(errors), None),
            "stream_count": len(streams),
        })
        if verdict.get("action") == "raise":
            raise errors[verdict["source"]]
        if verdict.get("action") == "raise_no_stream":
            raise ValueError(verdict["message"])
        # rematrix_maxval=1.0：下混系数归一到与旧手写 mean 等价
        # （双声道同相峰值不变），默认 swresample 会 +3dB 增益、
        # 满幅立体声下混后削波；差分实测见测试文件。
        resampler = av.audio.resampler.AudioResampler(
            format="flt",
            layout="mono",
            rate=TARGET_SAMPLE_RATE,
            options={"rematrix_maxval": "1.0"},
        )
        try:
            for frame in container.decode(streams[0]):
                for out in resampler.resample(frame):
                    arr = out.to_ndarray().reshape(-1).astype(np.float32)
                    total += int(arr.size)
                    verdict = _chunk_verdict(total)
                    if verdict.get("action") == "raise_too_long":
                        raise ValueError(verdict["message"])
                    chunks.append(arr)
            for out in resampler.resample(None):
                arr = out.to_ndarray().reshape(-1).astype(np.float32)
                total += int(arr.size)
                verdict = _chunk_verdict(total)
                if verdict.get("action") == "raise_too_long":
                    raise ValueError(verdict["message"])
                chunks.append(arr)
        except _CoreDown as down:
            raise down.original from down
        except ValueError:
            verdict = _judge({
                "phase": "decode_error", "is_value_error": True})
            if verdict.get("action") == "raise_original":
                raise
            raise ValueError(verdict["message"]) from None  # pragma: no cover
        except Exception as exc:  # noqa: BLE001 - 解码中途坏帧转人话
            verdict = _judge({
                "phase": "decode_error", "is_value_error": False})
            raise ValueError(verdict["message"]) from exc
    finally:
        container.close()
    verdict = _judge({
        "phase": "finish",
        "total_zero": total == 0,
        "chunk_count": len(chunks),
    })
    if verdict.get("action") == "raise_no_sound":
        raise ValueError(verdict["message"])
    samples = (
        np.concatenate(chunks)
        if verdict.get("action") == "concat"
        else chunks[0]
    )
    return np.ascontiguousarray(samples, dtype=np.float32)
