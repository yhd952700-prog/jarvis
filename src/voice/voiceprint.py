"""声纹认人（说话人验证）：已落地（2026-11-15 第 4 段）。

做法（轻量，不用 torch）：
* 引擎：``sherpa-onnx``（Apache-2.0）+ ``onnxruntime``（MIT）；
  说话人嵌入模型是 3D-Speaker 的 ERes2Net-Base（中英文 16k），由
  sherpa-onnx 官方发布页转成 ONNX（约 38MB）。3D-Speaker 工具箱本身是
  Apache-2.0（GitHub modelscope/3D-Speaker 的 license 字段与 README
  原文）；sherpa-onnx 发布页注明“每个模型各有自己的许可，请看对应
  仓库”，对应仓库就是 3D-Speaker。模型文件**不随包带走**：第一次
  打开声纹时按需下载一次（见 :func:`start_model_download`），之后离线。
* 注册：每人录 2–3 句（建议 3 句，每句 1–30 秒），提特征向量后取
  平均（归一化）当“声纹”，只存本机；原始录音不存。
* 比对：余弦相似度 >= 阈值算“是本人”。默认阈值 0.5（sherpa-onnx
  说话人识别官方示例的默认值）；注册满 2 句自动标定：阈值 =
  ``min(同人两两相似度) - 0.05``，钳在 [0.30, 0.65]。
  沙箱实测（真人声，sherpa-onnx 发布页自带的 fangjun / leijun /
  liudehua 测试录音）：同人 0.647–0.824，异人 0.003–0.282，默认阈值
  0.5 落在分离带中间。真人声标定仍要 Hughes 在他机器上录自己的声音
  再跑一遍——这里的数字是公开测试录音的，不是他的声音。
* 不做登录时用声纹验身（没人提这个要求）：只做注册、验证（设置里
  “验证一下”）、状态、删除。登录联动是以后的一步。

隐私规矩（Hughes 授权，写死，不可绕过）：
1. 只存本机（``<数据目录>/voice/voiceprint.json`` + ``voiceprint.key``）。
2. 只有账号本人能看：记录按账号隔离，端点只认令牌主体；主账号也
   看不到子账号的声纹（ViewAs 视角下一律 403）；不给主账号加
   “删子账号声纹”的功能。
3. 随时能删：删了就是真删掉（记录与密文一起删）。
4. 不进备份、不进迁移包、不进导出：两个文件名在
   ``src/upgrade/backups.py`` 的“不得打包”名单里（有测试）。
5. 特征加密存：复用 ``src/gateway/totp.py`` 的 AES-GCM 模式——32 字节
   密钥单独存 ``voiceprint.key``（0600），AAD 绑账号与用途
   ``voiceprint-embedding-v1:<账号>``；密钥丢了旧特征解不开，只能
   重新注册（不静默回落到明文）。
"""

from __future__ import annotations

import base64
import hashlib
import logging
import os
import secrets
import threading
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

from src.common.atomic_write import (
    atomic_write_bytes,
    delete_principal_record,
    get_principal_record,
    load_principals_store,
    put_principal_record,
    save_principals_store,
)
from src.common.cosine import cosine_similarity as _cosine_authority
from src.common.rate_value import sample_rate_or_default
from src.common.ratio_value import bounded_ratio, ratio_or_default
from src.common.download_value import (
    judged_content_length, judged_download_state, open_fresh_download_file)
from src.common.engines import EngineUnavailableError, data_dir
from src.voice.sherpa_probe import sherpa_available as _sherpa_available
from src.common.fs_permissions import chmod_owner_only as _secure_chmod
from src._time import utc_now_iso_aware as _now_iso
from src.common.base64_codec import b64_decode
from src.common.voice_shape_value import (
    enroll_clips_or_raise, principal_or_empty,
    recording_bytes_or_raise, recording_filename_or_default,
    similarities_or_empty,
)

# numpy 只在真正解码/提特征时懒加载（_require_numpy）：状态端点
# （GET /v1/voice/voiceprint/status，工作台一打开就打）绝不能为了报
# 状态先导入 numpy 原生扩展——Windows 上首次 DLL 加载持 GIL 卡住
# （Defender 扫描/冷加载）会把整个网关连事件循环一起冻住数分钟
# （2026-12-24 L06 run 51649606731 线程栈实证）。

logger = logging.getLogger(__name__)

#: 说话人嵌入模型（sherpa-onnx 官方发布页的 speaker-recongition-models）。
MODEL_NAME = "3dspeaker_speech_eres2net_base_sv_zh-cn_3dspeaker_16k.onnx"
MODEL_URL = (
    "https://github.com/k2-fsa/sherpa-onnx/releases/download/"
    f"speaker-recongition-models/{MODEL_NAME}"
)
#: 2026-11-15 实测下载：39,593,761 字节，与发布页 checksum.txt 一致。
MODEL_SIZE_BYTES = 39_593_761
MODEL_SHA256 = "1a331345f04805badbb495c775a6ddffcdd1a732567d5ec8b3d5749e3c7a5e4b"
MODEL_SOURCE = (
    "sherpa-onnx speaker-recongition-models 发布页，源模型为 "
    "ModelScope 3D-Speaker 的 ERes2Net-Base（Apache-2.0）"
)
MODEL_LICENSE = "Apache-2.0（3D-Speaker 工具箱；见 modelscope/3D-Speaker）"

#: 默认阈值：sherpa-onnx 说话人识别官方示例的默认值（余弦相似度）。
DEFAULT_THRESHOLD = 0.5
#: 标定阈值的钳制带：低于 0.30 误认太多，高于 0.65 自己的声音都可能认不出。
CALIBRATED_MIN = 0.30
CALIBRATED_MAX = 0.65
#: 标定时从最小同人相似度里扣掉的余量。
CALIBRATION_MARGIN = 0.05
#: 同人最小相似度低于这个值，标定结果标“不可靠”（录音质量/内容有问题）。
RELIABLE_INTRA_MIN = 0.5

#: 单句录音：最短 1 秒（模型至少要 1 秒才有稳定特征），最长 30 秒。
MIN_CLIP_SECONDS = 1.0
MAX_CLIP_SECONDS = 30.0
#: 录音太轻（均方根低于此值）算“没收到声音”，不拿静音去注册/验证。
MIN_RMS = 0.002
#: 单条上传上限：25MB（与 STT 同口径）。
MAX_AUDIO_BYTES = 25 * 1024 * 1024

#: 建议注册句数（界面文案用；只 1 句也能注册，但阈值标定不了）。
RECOMMENDED_SAMPLES = 3

VOICEPRINT_STORE_ENV = "JARVIS_VOICEPRINT_STORE_FILE"
VOICEPRINT_KEY_ENV = "JARVIS_VOICEPRINT_KEY_FILE"
VOICEPRINT_MODEL_ENV = "JARVIS_VOICEPRINT_MODEL_FILE"

#: 隐私规矩（写死进状态响应与界面，不可由设置改掉）。
PRIVACY_RULES: Dict[str, Any] = {
    "stored_locally_only": True,
    "visible_only_to_self": True,
    "deletable_anytime": True,
    "included_in_backup": False,
    "included_in_export": False,
    "raw_audio_stored": False,
    "text": (
        "声纹只存本机，只有你本人能看，随时能删，不进备份、不进迁移包、"
        "不进导出；原始录音不保存，只存加密后的声纹特征。主账号也看不到"
        "子账号的声纹。"
    ),
}

_INSTALL_HINT = (
    "声纹认人还没装好：先装 sherpa-onnx（pip install sherpa-onnx，"
    "Apache-2.0，含 onnxruntime MIT），再打开声纹按需下载一次说话人"
    "模型（约 38MB，来源：sherpa-onnx speaker-recongition-models 发布页，"
    "之后离线可用）；最后录 2–3 句注册，标定比对阈值。"
)

_store_lock = threading.RLock()
_extractor_lock = threading.Lock()
_extractor: Any = None
_extractor_model: Optional[str] = None


# --------------------------------------------------------------------------- #
# 路径
# --------------------------------------------------------------------------- #


def voiceprint_dir() -> Path:
    return data_dir() / "voice" / "voiceprint"


def model_path() -> Path:
    explicit = (os.environ.get(VOICEPRINT_MODEL_ENV) or "").strip()
    if explicit:
        return Path(explicit).expanduser()
    return voiceprint_dir() / MODEL_NAME


def store_path() -> str:
    explicit = (os.environ.get(VOICEPRINT_STORE_ENV) or "").strip()
    if explicit:
        return explicit
    return str(data_dir() / "voice" / "voiceprint.json")


def key_path() -> str:
    explicit = (os.environ.get(VOICEPRINT_KEY_ENV) or "").strip()
    if explicit:
        return explicit
    return str(data_dir() / "voice" / "voiceprint.key")


# --------------------------------------------------------------------------- #
# 音频解码：wav 用标准库；其余格式走 ffmpeg（没有就老实说）
# --------------------------------------------------------------------------- #


def _require_numpy() -> Any:
    try:
        import numpy
    except ImportError as exc:
        raise EngineUnavailableError(
            "声纹认人需要 numpy（onnxruntime 的依赖），本机没有装。",
            "pip install numpy（或重装 sherpa-onnx，它会一起装上）。",
        ) from exc
    return numpy


def decode_audio(data: bytes, filename: str = "recording.wav") -> Any:
    """录音字节 -> 16kHz 单声道 float32 样本（[-1, 1]）。

    全部格式走唯一解码权威 ``src.voice.audio_decode``（PyAV，随包
    依赖，不再依赖本机 ffmpeg 二进制）。太短、太长、太轻、太大的
    录音直接报原因，不拿去提特征。
    """
    _require_numpy()
    data = recording_bytes_or_raise(data)
    suffix = Path(
        recording_filename_or_default(filename)).suffix.lower()
    if not data:
        raise ValueError("录音是空的，请重新录一段再发。")
    if len(data) > MAX_AUDIO_BYTES:
        raise ValueError(f"录音太大（{len(data) // (1024 * 1024)}MB），单条上限 25MB，请分段发。")
    if suffix not in {".wav", ".mp3", ".m4a", ".ogg", ".webm", ".flac", ".aac", ".opus"}:
        raise ValueError(f"不支持的录音格式：{suffix or '（没写后缀）'}；请传 wav / mp3 / m4a / webm / ogg / flac。")
    from src.voice.audio_decode import decode_to_16k_mono

    samples = decode_to_16k_mono(data)
    seconds = len(samples) / 16000
    if seconds < MIN_CLIP_SECONDS:
        raise ValueError(f"录音太短（{seconds:.1f} 秒），至少录 1 秒再试。")
    if seconds > MAX_CLIP_SECONDS:
        raise ValueError(f"录音太长（{seconds:.0f} 秒），单句上限 30 秒，请分段录。")
    # Too-quiet gate loudness is the volume authority: NaN/Inf
    # samples read as silence and are rejected, never bypass
    # the gate as maximum loudness (volume-sweep 2026-12-26).
    from src.common.volume_value import rms_volume

    rms = rms_volume(samples)
    if rms < MIN_RMS:
        raise ValueError("这段录音太轻、几乎没声音，请靠近麦克风再录一段。")
    return samples


# --------------------------------------------------------------------------- #
# 特征提取（sherpa-onnx 3D-Speaker ERes2Net-Base）
# --------------------------------------------------------------------------- #


def _get_extractor() -> Any:
    """懒加载的单例提特征器；模型没下载时如实报，不编特征。"""
    global _extractor, _extractor_model
    path = model_path()
    with _extractor_lock:
        if _extractor is not None and _extractor_model == str(path):
            return _extractor
        if not _sherpa_available():
            raise EngineUnavailableError(
                "声纹认人还没装好：sherpa-onnx 没装，提不出声纹特征。",
                "pip install sherpa-onnx（Apache-2.0），再打开声纹下载一次模型。",
            )
        if not path.is_file():
            raise EngineUnavailableError(
                "说话人特征模型还没下载（约 38MB），提不出声纹特征。",
                "在设置 → 声纹认人里点“下载模型”，联网一次，之后离线可用。",
            )
        import sherpa_onnx

        config = sherpa_onnx.SpeakerEmbeddingExtractorConfig(
            model=str(path), num_threads=2, provider="cpu"
        )
        _extractor = sherpa_onnx.SpeakerEmbeddingExtractor(config)
        _extractor_model = str(path)
        return _extractor


def _extract_embedding_from_samples(samples: Any, sample_rate: int = 16000) -> Any:
    """一段 16kHz 单声道样本 -> 归一化的 512 维声纹向量（float64）。

    测试用 monkeypatch 换掉这个函数（注入确定性向量）；生产走真模型。
    """
    npy = _require_numpy()
    extractor = _get_extractor()
    stream = extractor.create_stream()
    stream.accept_waveform(
        sample_rate_or_default(sample_rate),
        npy.asarray(samples, dtype=npy.float32))
    embedding = npy.asarray(extractor.compute(stream), dtype=npy.float64)
    norm = float(npy.linalg.norm(embedding))
    if norm == 0.0:
        raise ValueError("这段录音提不出声纹特征（全是静音或噪声），请重新录一段。")
    return embedding / norm


def cosine_similarity(a: Any, b: Any) -> float:
    """两段归一化向量的余弦相似度（-1..1；1 = 同一个人方向完全一致）。

    唯一权威 src.common.cosine（numpy，第十八批分片 B 收三套实现）：
    维度不一致/损坏/非有限一律 0.0 fail-closed——声纹判定 0 分即
    不匹配，绝不因损坏向量抛错或返回 NaN 误判。
    """
    return _cosine_authority(a, b)


# --------------------------------------------------------------------------- #
# 阈值标定
# --------------------------------------------------------------------------- #


def _stored_threshold(record: Dict[str, Any]) -> float:
    """Stored threshold, fail-closed to the default when unusable.

    Only calibrated/default values in [CALIBRATED_MIN, CALIBRATED_MAX]
    are ever written; a negative/NaN/percent-shaped stored value must
    never widen matching (score >= negative always matches).
    """
    return ratio_or_default(
        record.get("threshold"), DEFAULT_THRESHOLD,
        low=CALIBRATED_MIN, high=CALIBRATED_MAX)


def calibrate_threshold(intra_similarities: Sequence[float]) -> Tuple[float, Dict[str, Any]]:
    """按注册样本两两相似度定阈值。

    满 2 句才标定：阈值 = 最小同人相似度 - 0.05，钳在 [0.30, 0.65]；
    只有 1 句标定不了，回默认阈值并老实说没标定。同人相似度本身就很低
    （< 0.5）时标“不可靠”：录音可能有问题，界面会提示重录。
    """
    values = [
        value for value in (
            bounded_ratio(v, low=-1.0, high=1.0)
            for v in similarities_or_empty(intra_similarities)
        ) if value is not None
    ]
    if len(values) < 1:
        return DEFAULT_THRESHOLD, {
            "calibrated": False, "reliable": False,
            "intra_min": None, "intra_mean": None,
            "reason": "注册样本不足 2 句，无法标定。",
        }
    intra_min = min(values)
    intra_mean = sum(values) / len(values)
    threshold = min(max(intra_min - CALIBRATION_MARGIN, CALIBRATED_MIN), CALIBRATED_MAX)
    return threshold, {
        "calibrated": True,
        "reliable": bool(intra_min >= RELIABLE_INTRA_MIN),
        "intra_min": intra_min,
        "intra_mean": intra_mean,
        "reason": "" if intra_min >= RELIABLE_INTRA_MIN else "同人相似度偏低，建议重录更清楚的注册语音。",
    }


def _pairwise_intra(embeddings: Sequence[Any]) -> List[float]:
    pairs: List[float] = []
    for i in range(len(embeddings)):
        for j in range(i + 1, len(embeddings)):
            pairs.append(cosine_similarity(embeddings[i], embeddings[j]))
    return pairs


# --------------------------------------------------------------------------- #
# 加密存储（复用 totp.py 的 AES-GCM 模式：密钥文件 0600、AAD 绑账号与用途）
# --------------------------------------------------------------------------- #


def _load_or_create_key() -> bytes:
    path = Path(key_path())
    if path.is_file():
        from src.common.atomic_write import read_bounded_bytes

        key = read_bounded_bytes(path, 1024 * 1024)
        if len(key) != 32:
            raise ValueError("声纹密钥文件损坏（长度不对），请删除声纹注册后重新注册")
        return key
    key = secrets.token_bytes(32)
    path.parent.mkdir(parents=True, exist_ok=True)
    atomic_write_bytes(str(path), key)
    _secure_chmod(str(path))
    return key


def _encrypt_embedding(principal: str, raw: bytes) -> str:
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM

    key = _load_or_create_key()
    nonce = secrets.token_bytes(12)
    aad = f"voiceprint-embedding-v1:{principal}".encode("utf-8")
    blob = AESGCM(key).encrypt(nonce, raw, aad)
    return base64.b64encode(nonce + blob).decode("ascii")


def _decrypt_embedding(principal: str, stored: str) -> Optional[bytes]:
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM

    try:
        raw = b64_decode(str(stored or "").encode("ascii"))
        nonce, blob = raw[:12], raw[12:]
        key = _load_or_create_key()
        aad = f"voiceprint-embedding-v1:{principal}".encode("utf-8")
        return AESGCM(key).decrypt(nonce, blob, aad)
    except Exception:  # noqa: BLE001 - 解不开就是“没有可用声纹”，不展开原因
        logger.warning("声纹特征解密失败 principal=%s", principal)
        return None


def _vec_to_bytes(vec: Any) -> bytes:
    npy = _require_numpy()
    return npy.asarray(vec, dtype="<f4").tobytes()


def _bytes_to_vec(raw: bytes) -> Any:
    npy = _require_numpy()
    return npy.frombuffer(raw, dtype="<f4").astype(npy.float64)


def _empty_record() -> Dict[str, Any]:
    return {
        "embedding_enc": "",
        "samples_enc": [],
        "threshold": DEFAULT_THRESHOLD,
        "calibrated": False,
        "reliable": False,
        "sample_count": 0,
        "intra_min": None,
        "intra_mean": None,
        "model": MODEL_NAME,
        "enrolled_at": None,
        "updated_at": None,
    }


def _load_store() -> Dict[str, Any]:
    return load_principals_store(
        store_path(), label="声纹", error_type=ValueError)


def _save_store(data: Dict[str, Any]) -> None:
    save_principals_store(store_path(), data)


def _get_record(principal: str) -> Dict[str, Any]:
    return get_principal_record(
        store_path(), principal, _empty_record(),
        label="声纹", error_type=ValueError)


def _put_record(principal: str, record: Dict[str, Any]) -> None:
    with _store_lock:
        put_principal_record(
            store_path(), principal, record,
            label="声纹", error_type=ValueError)


def _delete_record(principal: str) -> bool:
    with _store_lock:
        return delete_principal_record(
            store_path(), principal,
            label="声纹", error_type=ValueError)


# --------------------------------------------------------------------------- #
# 注册 / 验证 / 标定 / 删除（只认 principal，不认请求体里的任何名字）
# --------------------------------------------------------------------------- #


def enroll(principal: str, clips: Sequence[Tuple[Any, str]]) -> Dict[str, Any]:
    """注册：``clips`` 是 ``(16kHz 单声道样本, 文件名)`` 的列表。

    每句提一个向量；平均后归一化当声纹；满 2 句自动标定阈值。重新注册会
    覆盖上一次的声纹（旧的密文一起换掉）。只返回摘要，不返回向量。
    """
    npy = _require_numpy()
    principal = principal_or_empty(principal)
    if not principal:
        raise ValueError("注册声纹需要先登录（没有账号）。")
    clips = enroll_clips_or_raise(clips)
    if not clips:
        raise ValueError("注册至少要录 1 句；建议录 2–3 句，认得更准。")
    embeddings = []
    for samples, _filename in clips:
        arr = npy.asarray(samples, dtype=npy.float32)
        seconds = len(arr) / 16000
        if seconds < MIN_CLIP_SECONDS:
            raise ValueError(f"有一句录音太短（{seconds:.1f} 秒），至少录 1 秒再试。")
        if seconds > MAX_CLIP_SECONDS:
            raise ValueError("有一句录音太长（超过 30 秒），请分段录。")
        embeddings.append(_extract_embedding_from_samples(arr))
    mean_vec = npy.mean(npy.stack(embeddings), axis=0)
    norm = float(npy.linalg.norm(mean_vec))
    if norm == 0.0:
        raise ValueError("这几句录音提不出声纹特征，请重新录一段。")
    mean_vec = mean_vec / norm
    pairs = _pairwise_intra(embeddings)
    threshold, report = calibrate_threshold(pairs)
    now = _now_iso()
    record = _get_record(principal)
    record.update(
        {
            "embedding_enc": _encrypt_embedding(principal, _vec_to_bytes(mean_vec)),
            "samples_enc": [
                _encrypt_embedding(principal, _vec_to_bytes(vec)) for vec in embeddings
            ],
            "threshold": threshold,
            "calibrated": bool(report["calibrated"]),
            "reliable": bool(report["reliable"]),
            "sample_count": len(embeddings),
            "intra_min": report["intra_min"],
            "intra_mean": report["intra_mean"],
            "model": MODEL_NAME,
            "enrolled_at": record.get("enrolled_at") or now,
            "updated_at": now,
        }
    )
    _put_record(principal, record)
    return {
        "enrolled": True,
        "sample_count": len(embeddings),
        "threshold": threshold,
        "calibrated": bool(report["calibrated"]),
        "reliable": bool(report["reliable"]),
        "intra_min": report["intra_min"],
        "intra_mean": report["intra_mean"],
        "calibration_note": report["reason"],
        "model": MODEL_NAME,
    }


def verify(principal: str, samples: Any) -> Dict[str, Any]:
    """验证：这段声音是不是 ``principal`` 本人。

    没注册返回 ``not_enrolled``（不是“认错”）；注册了返回分数与阈值，
    ``matched`` = 分数 >= 阈值。分数是余弦相似度，不是概率。
    """
    npy = _require_numpy()
    principal = principal_or_empty(principal)
    record = _get_record(principal) if principal else _empty_record()
    if not record.get("embedding_enc"):
        return {
            "matched": False, "score": None,
            "threshold": None, "enrolled": False,
            "reason": "not_enrolled",
            "message": "还没注册声纹：先录 2–3 句注册，再来验证。",
        }
    raw = _decrypt_embedding(principal, str(record["embedding_enc"]))
    if raw is None:
        return {
            "matched": False, "score": None,
            "threshold": _stored_threshold(record),
            "enrolled": True, "reason": "decrypt_failed",
            "message": "声纹解不开了（密钥文件可能丢了），请删除后重新注册。",
        }
    query = _extract_embedding_from_samples(npy.asarray(samples, dtype=npy.float32))
    score = cosine_similarity(query, _bytes_to_vec(raw))
    threshold = _stored_threshold(record)
    matched = bool(score >= threshold)
    return {
        "matched": matched,
        "score": round(score, 3),
        "threshold": threshold,
        "enrolled": True,
        "reason": "matched" if matched else "not_matched",
        "message": "认出来是你。" if matched else "这段声音不像你注册的声纹。",
    }


def calibrate(principal: str) -> Dict[str, Any]:
    """用已存的注册样本重算阈值（注册后、或觉得认得不准时点一次）。"""
    principal = principal_or_empty(principal)
    record = _get_record(principal) if principal else _empty_record()
    samples_enc = record.get("samples_enc") or []
    if not samples_enc:
        raise ValueError("还没注册声纹，没法标定阈值；先录 2–3 句注册。")
    embeddings = []
    for stored in samples_enc:
        raw = _decrypt_embedding(principal, str(stored))
        if raw is None:
            raise ValueError("声纹解不开了（密钥文件可能丢了），请删除后重新注册。")
        embeddings.append(_bytes_to_vec(raw))
    threshold, report = calibrate_threshold(_pairwise_intra(embeddings))
    record["threshold"] = threshold
    record["calibrated"] = bool(report["calibrated"])
    record["reliable"] = bool(report["reliable"])
    record["intra_min"] = report["intra_min"]
    record["intra_mean"] = report["intra_mean"]
    record["updated_at"] = _now_iso()
    _put_record(principal, record)
    return {
        "threshold": threshold,
        "calibrated": bool(report["calibrated"]),
        "reliable": bool(report["reliable"]),
        "intra_min": report["intra_min"],
        "intra_mean": report["intra_mean"],
        "sample_count": len(embeddings),
        "calibration_note": report["reason"],
    }


def delete_enrollment(principal: str) -> bool:
    """删除自己的声纹注册：记录与密文一起删，真没了（没有回收站）。"""
    judged = principal_or_empty(principal)
    return _delete_record(judged) if judged else False


# --------------------------------------------------------------------------- #
# 模型按需下载（打开声纹时下一次，不是装机时下）
# --------------------------------------------------------------------------- #


class _VoiceprintDownloadState:
    def __init__(self) -> None:
        self.lock = threading.Lock()
        self.running = False
        self.downloaded = 0
        self.total = MODEL_SIZE_BYTES
        self.error = ""
        self.done = False


_DOWNLOAD = _VoiceprintDownloadState()


def _download_model() -> None:
    """后台下载模型文件（约 38MB），下完验大小与 SHA-256 再落盘。"""
    target_dir = voiceprint_dir()
    target = target_dir / MODEL_NAME
    tmp_path = target_dir / (MODEL_NAME + ".downloading")
    try:
        target_dir.mkdir(parents=True, exist_ok=True)
        request = urllib.request.Request(MODEL_URL, headers={"User-Agent": "Jarvis/voiceprint"})
        with urllib.request.urlopen(request, timeout=120) as resp:
            total = judged_content_length(
                resp.headers.get("Content-Length"),
                MODEL_SIZE_BYTES, MODEL_SIZE_BYTES)
            with _DOWNLOAD.lock:
                _DOWNLOAD.total = total
            hasher = hashlib.sha256()
            downloaded = 0
            with open_fresh_download_file(tmp_path) as out:
                while True:
                    chunk = resp.read(1024 * 256)
                    if not chunk:
                        break
                    downloaded += len(chunk)
                    if downloaded > MODEL_SIZE_BYTES:
                        raise ValueError("声纹模型下载超长，请重试。")
                    out.write(chunk)
                    hasher.update(chunk)
                    with _DOWNLOAD.lock:
                        _DOWNLOAD.downloaded = downloaded
        if tmp_path.stat().st_size != MODEL_SIZE_BYTES:
            raise ValueError(
                f"模型文件大小不对（下到 {tmp_path.stat().st_size} 字节，"
                f"应为 {MODEL_SIZE_BYTES} 字节），请重试。"
            )
        if hasher.hexdigest() != MODEL_SHA256:
            raise ValueError("模型文件校验没通过（SHA-256 对不上），请重试。")
        tmp_path.replace(target)
        with _DOWNLOAD.lock:
            _DOWNLOAD.done = True
            _DOWNLOAD.running = False
    except Exception as exc:  # noqa: BLE001 - 下载失败要如实报给界面
        logger.warning("声纹模型下载失败：%s", exc)
        try:
            tmp_path.unlink(missing_ok=True)
        except OSError:
            pass
        with _DOWNLOAD.lock:
            _DOWNLOAD.error = str(exc)
            _DOWNLOAD.running = False


def start_model_download() -> Dict[str, Any]:
    """开始下载模型（已下好直接报 done；下载中不重复开）。"""
    if model_path().is_file():
        return {"started": False, "done": True, "downloaded": MODEL_SIZE_BYTES,
                "total": MODEL_SIZE_BYTES, "error": ""}
    with _DOWNLOAD.lock:
        if _DOWNLOAD.running is True:
            state = judged_download_state(
                _DOWNLOAD.running, _DOWNLOAD.done,
                _DOWNLOAD.downloaded, _DOWNLOAD.total, "",
                default_total=MODEL_SIZE_BYTES)
            return {"started": False, "done": False,
                    "downloaded": state["downloaded"],
                    "total": state["total"], "error": ""}
        _DOWNLOAD.running = True
        _DOWNLOAD.downloaded = 0
        _DOWNLOAD.error = ""
        _DOWNLOAD.done = False
    try:
        thread = threading.Thread(target=_download_model, name="voiceprint-model-download", daemon=True)
        thread.start()
    except Exception as exc:  # noqa: BLE001 - 线程起不来不能假装在下载
        with _DOWNLOAD.lock:
            _DOWNLOAD.running = False
            _DOWNLOAD.error = str(exc) or repr(exc)
        return {"started": False, "done": False, "downloaded": 0,
                "total": MODEL_SIZE_BYTES, "error": _DOWNLOAD.error}
    return {"started": True, "done": False, "downloaded": 0,
            "total": MODEL_SIZE_BYTES, "error": ""}


def model_download_status() -> Dict[str, Any]:
    with _DOWNLOAD.lock:
        state = judged_download_state(
            _DOWNLOAD.running, _DOWNLOAD.done,
            _DOWNLOAD.downloaded, _DOWNLOAD.total,
            _DOWNLOAD.error, default_total=MODEL_SIZE_BYTES)
        state.pop("file", None)
        if model_path().is_file():
            state["done"] = True
    if model_path().is_file():
        state["done"] = True
        state["downloaded"] = MODEL_SIZE_BYTES
    return state


# --------------------------------------------------------------------------- #
# 状态（给 GET /v1/voice/voiceprint/status 用，不触发下载）
# --------------------------------------------------------------------------- #


def voiceprint_status(principal: str = "") -> Dict[str, Any]:
    """声纹认人可用状态：有模型才算“可用”，没注册就老实说没注册。"""
    principal = principal_or_empty(principal)
    sherpa = _sherpa_available()
    model_file = model_path()
    model_present = model_file.is_file()
    available = bool(sherpa and model_present)
    record = _get_record(principal) if principal else _empty_record()
    enrolled = bool(record.get("embedding_enc"))
    missing: List[str] = []
    if not sherpa:
        missing.append("sherpa-onnx 还没装（pip install sherpa-onnx）。")
    if not model_present:
        missing.append(
            "说话人特征模型还没下载（3D-Speaker ERes2Net-Base，约 38MB；"
            "在设置 → 声纹认人里点“下载模型”，联网一次，之后离线可用）。"
        )
    if not enrolled:
        missing.append("还没有注册录音：先录 2–3 句注册，贾维斯才认得出你。")
    elif not record.get("calibrated"):
        missing.append("比对阈值还没标定：只录了 1 句，再录 1 句就自动标定。")
    if available:
        install_hint = ""
    elif not sherpa:
        install_hint = _INSTALL_HINT
    elif not model_present:
        install_hint = (
            "在设置 → 声纹认人里点“下载模型”（约 38MB，联网一次，"
            "来源：sherpa-onnx speaker-recongition-models 发布页，之后离线可用）。"
        )
    elif not enrolled:
        install_hint = "录 2–3 句注册，标定比对阈值。"
    else:  # 引擎、模型、注册都在却不可用（防御分支）
        install_hint = ""
    return {
        "available": available,
        "engine": "sherpa-onnx" if available else None,
        "model": MODEL_NAME if model_present else None,
        "model_present": model_present,
        "model_size_mb": round(MODEL_SIZE_BYTES / (1024 * 1024), 1),
        "model_source": MODEL_SOURCE,
        "model_license": MODEL_LICENSE,
        "model_download": model_download_status(),
        "enrolled": enrolled,
        "enrolled_at": record.get("enrolled_at") if enrolled else None,
        "sample_count": int(record.get("sample_count") or 0) if enrolled else 0,
        "threshold": _stored_threshold(record) if enrolled else None,
        "calibrated": bool(record.get("calibrated")) if enrolled else False,
        "reliable": bool(record.get("reliable")) if enrolled else False,
        "enrolled_speakers": [principal] if enrolled and principal else [],
        "missing": missing,
        "install_hint": install_hint,
        "note": (
            "声纹只认“是不是你本人”，不做登录验身；验证只在设置里“验证一下”。"
            if available else
            "声纹认人还没接好：缺上面列的东西，贾维斯分不清是谁在说话，也不会假装分得清。"
        ),
        "privacy": dict(PRIVACY_RULES),
        "default_threshold": DEFAULT_THRESHOLD,
    }
