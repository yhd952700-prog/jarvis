"""录音字节 -> 16kHz 单声道 float32 样本唯一权威（V3 多模态提前线分片 A）。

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

_HINT = (
    "音频解码组件 PyAV 没装好：重装 Jarvis 随包依赖即可"
    "（pip install \"av>=18.1,<19\"），装好后重新发这段录音。"
)


def _require_av_numpy() -> tuple:
    try:
        import av
        import numpy as np
    except Exception as exc:  # noqa: BLE001 - 缺引擎如实报 503，不编结果
        raise EngineUnavailableError(
            "音频解码组件 PyAV 没装好，这段录音解不开。", _HINT
        ) from exc
    return av, np


def decode_to_16k_mono(data: bytes) -> Any:
    """任意常见录音字节 -> 16kHz 单声道 float32 样本（[-1, 1]）。

    wav（含 float/24 位/多声道/任意采样率）与 mp3/m4a/webm/ogg/
    flac/aac/opus 等容器统一走 PyAV 解码 + libswresample 下混重采样，
    不再按后缀分路、不再依赖本机 ffmpeg 二进制。
    """
    av, np = _require_av_numpy()
    if not data:
        raise ValueError("录音是空的，请重新录一段再发。")
    try:
        container = av.open(io.BytesIO(data))
    except Exception as exc:  # noqa: BLE001 - 坏文件转人话，不漏堆栈
        raise ValueError("这段录音读不出来（格式不对或文件坏了），请重新录一段。") from exc
    chunks: list = []
    total = 0
    try:
        streams = [s for s in container.streams if s.type == "audio"]
        if not streams:
            raise ValueError("这段文件里没有声音轨道，请重新录一段。")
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
                    if total > MAX_DECODED_SAMPLES:
                        raise ValueError(
                            "这段录音太长（超过 20 分钟），请分段发。"
                        )
                    chunks.append(arr)
            for out in resampler.resample(None):
                arr = out.to_ndarray().reshape(-1).astype(np.float32)
                total += int(arr.size)
                if total > MAX_DECODED_SAMPLES:
                    raise ValueError("这段录音太长（超过 20 分钟），请分段发。")
                chunks.append(arr)
        except ValueError:
            raise
        except Exception as exc:  # noqa: BLE001 - 解码中途坏帧转人话
            raise ValueError(
                "这段录音解不出来（格式不对或文件坏了），请重新录一段。"
            ) from exc
    finally:
        container.close()
    if total == 0:
        raise ValueError("这段录音里没有声音，请重新录一段。")
    samples = np.concatenate(chunks) if len(chunks) > 1 else chunks[0]
    return np.ascontiguousarray(samples, dtype=np.float32)
