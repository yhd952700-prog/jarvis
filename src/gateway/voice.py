"""语音 HTTP 面（0.4.6 F 组，6-1）。

* ``GET /v1/voice/status`` — STT/TTS 装好没有、用的哪个引擎、模型放哪。
* ``POST /v1/voice/transcribe`` — 录音文件 -> 文字（再由前端把文字发给助手）。
* ``POST /v1/voice/speak`` — 文字 -> wav 音频（前端播放）。

引擎没装时一律 503 + 中文原因 + 安装提示，不编结果。录音与文字
只在本机处理，不送上云。挂载时由 ``main.py`` 加人类主权闸门。
"""

from __future__ import annotations

import asyncio
import concurrent.futures
import functools
import logging
import os
import threading
from typing import Any, Dict

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.responses import Response
from pydantic import BaseModel, Field

from src.common.engines import EngineUnavailableError
from src.common.subtitle_value import plain_text_or_empty
from src.common.voice_shape_value import (
    chars_or_zero,
    cost_or_zero,
    error_text_or_neutral,
    gateway_space_or_none,
    header_label_or_unknown,
    interrupt_ms_or_default,
    label_or_empty,
    listening_flag,
    providers_or_empty,
    result_text_or_empty,
    segment_shape_or_raise,
    segments_container_or_raise,
    speaker_index_or_none,
    status_section_or_empty,
    timing_input_or_none,
    turn_bounds_or_raise,
)
from src.voice.settings import (
    DEFAULT_INTERRUPT_COOLDOWN_MS,
    DEFAULT_INTERRUPT_MIN_MS,
    load_voice_settings,
    save_voice_settings,
    validate_voice_settings,
)
from src.voice.providers import (
    TtsBudgetExceededError,
    get_stt_provider,
    get_tts_provider,
    tts_cloud_budget_status,
    voice_pipeline_status,
)
from src.voice.tts import DEFAULT_VOICE

from .account_context import (
    AccountContext,
    deny,
    require_account_principal,
    require_write_account_principal,
)
from .policy import require_write_principal
from .space_guard import require_space_context

router = APIRouter(prefix="/v1/voice", tags=["voice"])

logger = logging.getLogger(__name__)

# Async voice endpoints ran STT/TTS/voiceprint/diarize/translate
# sync engines via bare asyncio.to_thread: admission was unbounded
# (probe: 20 concurrent transcribes all admitted, queued in the
# default executor pinning up to 25MB audio each, zero refusals, a
# hung engine queued every later request behind it forever).
# Bounded admission on a dedicated pool shared by all voice faces;
# full fails fast 503 retryable before touching the engine, and
# the slot is released only when the worker thread truly ends
# (cancel of the awaiting request cannot free it early, so a
# cancelled enroll cannot double-write past the cap).
_VOICE_BLOCKING_LOCK = threading.Lock()
_VOICE_BLOCKING_INFLIGHT = 0
_VOICE_BLOCKING_POOL: concurrent.futures.ThreadPoolExecutor | None = None


def _max_voice_blocking_in_flight() -> int:
    raw = (os.environ.get("JARVIS_VOICE_MAX_BLOCKING_IN_FLIGHT")
           or "").strip()
    try:
        value = int(raw) if raw else 8
    except ValueError:
        value = 8
    return max(1, min(64, value))


async def _run_voice_blocking(fn, *args):
    global _VOICE_BLOCKING_INFLIGHT, _VOICE_BLOCKING_POOL
    with _VOICE_BLOCKING_LOCK:
        if _max_voice_blocking_in_flight() <= _VOICE_BLOCKING_INFLIGHT:
            raise HTTPException(status_code=503, detail={
                "code": "voice_busy", "retryable": True,
                "message": "语音处理繁忙，稍后再试。"})
        if _VOICE_BLOCKING_POOL is None:
            _VOICE_BLOCKING_POOL = \
                concurrent.futures.ThreadPoolExecutor(
                    max_workers=64,
                    thread_name_prefix="jarvis-voice-blocking")
        _VOICE_BLOCKING_INFLIGHT += 1
        pool = _VOICE_BLOCKING_POOL

    def _release(_future):
        global _VOICE_BLOCKING_INFLIGHT
        with _VOICE_BLOCKING_LOCK:
            _VOICE_BLOCKING_INFLIGHT = max(
                0, _VOICE_BLOCKING_INFLIGHT - 1)

    future = pool.submit(functools.partial(fn, *args))
    future.add_done_callback(_release)
    return await asyncio.wrap_future(future)



def _enroll_sync(principal: str, uploads: list) -> Dict[str, Any]:
    """decode + enroll 同步批处理（工作线程用，CA）。

    声纹解码/提特征/落盘是同步重活，async 端点直调会冻结网关
    事件循环；异常类型与旧直调一致，端点照旧映射 503/400。
    """
    from src.voice.voiceprint import decode_audio, enroll

    clips = [
        (decode_audio(data, name), name) for data, name in uploads
    ]
    return enroll(principal, clips)


def _verify_sync(principal: str, data: bytes, filename: str) -> Dict[str, Any]:
    """decode + verify 同步批处理（工作线程用，CA）。"""
    from src.voice.voiceprint import decode_audio, verify

    return verify(principal, decode_audio(data, filename))


def _require_self(context: AccountContext) -> str:
    """声纹只管自己的账号：ViewAs 只读视角下，主账号也看不到子账号的声纹。

    与 ``src/gateway/totp.py`` 的同名函数同一口径：视角一开就 403，
    绝不静默回落到查看者本人；写操作在路由前还会被 ViewAs 中间件拦一次。
    """
    if getattr(context, "viewed_as_by", None):
        raise deny(403, "ACCOUNT_SCOPE_DENIED", "无权执行该操作")
    return context.principal


def _validated_voice_space_id(context: AccountContext, space_id: str) -> str:
    """Space 后加层：带 space_id 必须服务端验 membership（非成员中性
    404，不泄漏存在性，绝不静默降全局）；空/global 归一未绑。"""
    space = gateway_space_or_none(space_id)
    if space is None:
        raise deny(404, "SPACE_NOT_FOUND", "未找到该空间")
    if not space:
        return ""
    require_space_context(context, space)
    return space


async def _read_capped_audio(upload: UploadFile) -> bytes:
    """录音上传限读：下游 25MB 上限（stt.MAX_AUDIO_BYTES 唯一权威）
    此前在全量读入内存后才查，超大上传先把内存吃满。
    按 media_tools 限读同口径只读 cap+1，超限 413。"""
    from src.voice.stt import MAX_AUDIO_BYTES

    data = await upload.read(MAX_AUDIO_BYTES + 1)
    if len(data) > MAX_AUDIO_BYTES:
        raise HTTPException(
            status_code=413,
            detail="录音太大，单条上限 25MB，请分段发。",
        )
    return data


class SpeakRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=2000)
    voice: str = Field(default=DEFAULT_VOICE)
    #: 可选 Space 归属（服务端验 membership；不带=未绑，判定恒账户总额）。
    space_id: str = Field(default="", max_length=200)
    #: 语速倍率 0.5–2.0，默认 1.0（正常语速）；合成时生效，音调不变。
    speed: float = Field(default=1.0, ge=0.5, le=2.0)


@router.get("/status")
def voice_status(
    space_id: str = "",
    context: AccountContext = Depends(require_account_principal),
) -> Dict[str, Any]:
    # 大升级 U3：状态走 provider 抽象（本机默认 / 云端显式配置），
    # note 按实际 provider 说实话——配了云端就不许再写"不送上云"。
    pipeline = status_section_or_empty(voice_pipeline_status(
        space_id=_validated_voice_space_id(context, space_id)
    ))
    providers = providers_or_empty(pipeline.get("providers"))
    cloud = any(value == "openai" for value in providers.values())
    settings = status_section_or_empty(load_voice_settings())
    return {
        "stt": status_section_or_empty(pipeline.get("stt")),
        "tts": status_section_or_empty(pipeline.get("tts")),
        "wake": status_section_or_empty(pipeline.get("wake")),
        "providers": providers,
        "session": status_section_or_empty(pipeline.get("session")),
        "ready": listening_flag(pipeline.get("ready")),
        # 全双工打断消费面（下一档 B）：打断阈值唯一权威
        # src/voice/settings.py，经 status 单通道给前端真显，
        # 不另起第二状态面；语音核心归全球新缺口线，本线不双做。
        "interrupt": {
            "interrupt_min_ms": interrupt_ms_or_default(
                settings.get("interrupt_min_ms"),
                DEFAULT_INTERRUPT_MIN_MS),
            "interrupt_cooldown_ms": interrupt_ms_or_default(
                settings.get("interrupt_cooldown_ms"),
                DEFAULT_INTERRUPT_COOLDOWN_MS),
        },
        "note": (
            "已配置云端语音引擎：录音/文字会发到所配置的云端服务。"
            if cloud
            else "语音全程离线本机跑，录音不送上云。"
        ),
    }


@router.post("/transcribe")
async def voice_transcribe(
    file: UploadFile = File(...),
    language: str = "zh",
) -> Dict[str, Any]:
    data = await _read_capped_audio(file)
    try:
        result = await _run_voice_blocking(
            lambda: get_stt_provider().transcribe(
                data, file.filename or "recording.webm", language))
    except EngineUnavailableError as exc:
        raise HTTPException(
            status_code=503,
            detail={"message": exc.detail, "install_hint": exc.install_hint},
        ) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=error_text_or_neutral(
            str(exc), "这段录音读不出来，请重新录一段再试。")) from exc
    except RuntimeError as exc:
        # 原始异常只进日志，用户面只给人话（验收 D3）。
        logger.warning("voice transcribe failed: %s", exc, exc_info=True)
        raise HTTPException(
            status_code=502,
            detail="语音识别失败：这段录音没能转成文字，请重新录一段再试；"
            "反复失败请检查语音模型是否已下载完整。",
        ) from exc
    return {
        "text": result_text_or_empty(getattr(result, "text", None)),
        "language": label_or_empty(getattr(result, "language", None)),
        "engine": label_or_empty(getattr(result, "engine", None)),
        "model": label_or_empty(getattr(result, "model", None)),
    }


@router.post("/speak")
async def voice_speak(
    body: SpeakRequest,
    context: AccountContext = Depends(require_account_principal),
) -> Response:
    space_id = _validated_voice_space_id(context, body.space_id)
    try:
        if space_id:
            result = await _run_voice_blocking(
                lambda: get_tts_provider().synthesize(
                    body.text, body.voice, body.speed, space_id=space_id
                )
            )
        else:
            result = await _run_voice_blocking(
                lambda: get_tts_provider().synthesize(
                    body.text, body.voice, body.speed))
    except TtsBudgetExceededError as exc:
        # 成本上限拒绝：429 + 上限/已花/本次预估全数报出，不只说“超了”。
        raise HTTPException(
            status_code=429,
            detail={
                "message": error_text_or_neutral(
                    str(exc), "云端语音合成已超成本上限，本次未调用、未花钱。"),
                "estimated_cost_usd": cost_or_zero(exc.estimated_cost_usd),
                "chars": chars_or_zero(exc.chars),
                "model": label_or_empty(exc.model),
                "daily_spent_usd": cost_or_zero(exc.daily_spent_usd),
                "daily_cap_usd": cost_or_zero(exc.daily_cap_usd),
                "monthly_spent_usd": cost_or_zero(exc.monthly_spent_usd),
                "monthly_cap_usd": cost_or_zero(exc.monthly_cap_usd),
            },
        ) from exc
    except EngineUnavailableError as exc:
        raise HTTPException(
            status_code=503,
            detail={"message": exc.detail, "install_hint": exc.install_hint},
        ) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=error_text_or_neutral(
            str(exc), "这段文字读不出来，请改短一点再试。")) from exc
    except RuntimeError as exc:
        logger.warning("voice speak failed: %s", exc, exc_info=True)
        raise HTTPException(
            status_code=502,
            detail="语音合成失败：没能把文字读出来，请稍后再试；"
            "反复失败请检查语音模型是否已下载完整。",
        ) from exc
    wav_bytes = getattr(result, "wav_bytes", None)
    if not isinstance(wav_bytes, (bytes, bytearray)):
        raise HTTPException(
            status_code=502,
            detail="语音合成失败：没能把文字读出来，请稍后再试。")
    headers = {
        "Content-Disposition": 'attachment; filename="reply.wav"',
        "X-Voice": header_label_or_unknown(getattr(result, "voice", None)),
        "X-Engine": header_label_or_unknown(getattr(result, "engine", None)),
        # 每调用预估成本（USD；本机引擎为 0.0）+ 云端当日/本月已花：
        # wav 响应体里塞不进 JSON，成本字段走响应头，不藏账。
        "X-Estimated-Cost-USD": (
            f"{cost_or_zero(getattr(result, 'estimated_cost_usd', None)):.6f}"),
        "X-TTS-Chars": str(chars_or_zero(getattr(result, "chars", None))),
    }
    if getattr(result, "engine", None) == "openai-audio":
        budget = status_section_or_empty(
            tts_cloud_budget_status(space_id=space_id))
        headers["X-TTS-Daily-Spent-USD"] = (
            f"{cost_or_zero(budget.get('spent_today_usd')):.6f}")
        headers["X-TTS-Monthly-Spent-USD"] = (
            f"{cost_or_zero(budget.get('spent_this_month_usd')):.6f}")
    return Response(
        content=bytes(wav_bytes),
        media_type="audio/wav",
        headers=headers,
    )


class TurnReportRequest(BaseModel):
    """前端上报一轮连续对话的诊断信息（只含文字与耗时，不含音频）。"""

    conversation_id: str = Field(..., min_length=1, max_length=200)
    turn_id: str = Field(default="")
    transcript: str = Field(default="", max_length=5000)
    reply_chars: int = Field(default=0, ge=0)
    interrupted: bool = Field(default=False)
    interrupt_reason: str = Field(default="", max_length=500)
    timings_ms: Dict[str, Any] = Field(default_factory=dict)


@router.post("/turns")
def report_voice_turn(
    body: TurnReportRequest,
    _: str = Depends(require_write_principal),
) -> Dict[str, Any]:
    """上报一轮对话的诊断记录（验收对表用；不进聊天历史，不存音频）。"""
    from src.voice.turns import finish_turn, note_timing, start_turn

    turn_id = body.turn_id
    finished = finish_turn(
        turn_id,
        transcript=body.transcript,
        reply_chars=body.reply_chars,
        interrupted=body.interrupted,
        interrupt_reason=body.interrupt_reason,
    ) if turn_id else None
    if finished is None:
        # 没给 turn_id，或给的轮次不存在（例如网关重启过）：新建一条再收尾。
        created = start_turn(body.conversation_id)
        turn_id = created["turn_id"]
        finished = finish_turn(
            turn_id,
            transcript=body.transcript,
            reply_chars=body.reply_chars,
            interrupted=body.interrupted,
            interrupt_reason=body.interrupt_reason,
        )
    for key, value in (body.timings_ms or {}).items():
        if key in ("speech_end_to_transcribe", "transcribe", "first_token", "first_audio"):
            judged = timing_input_or_none(value)
            if judged is not None:
                note_timing(turn_id, key, judged)
    return {"turn": finished}


@router.get("/settings")
def voice_settings() -> Dict[str, Any]:
    """当前语音调参（静音阈值四档 + 打断阈值；只含数字）。"""
    return load_voice_settings()


class VoiceSettingsUpdate(BaseModel):
    """保存语音调参：静音阈值只认 400/600/800/1200 四档（7-5 §5.1）。"""

    min_silence_duration_ms: int = Field(..., description="静音满多久算说完（毫秒）")
    interrupt_min_ms: int = Field(default=DEFAULT_INTERRUPT_MIN_MS, ge=100, le=1000)
    interrupt_cooldown_ms: int = Field(default=DEFAULT_INTERRUPT_COOLDOWN_MS, ge=0, le=2000)


@router.put("/settings")
def update_voice_settings(
    body: VoiceSettingsUpdate,
    # R6 Fix-A (R6-2, C-0874): shared voice tuning -- viewer gets 403.
    # (This route previously carried no principal dependency at all; the
    # router-level human gate only proved authentication, not write role.)
    _: str = Depends(require_write_principal),
) -> Dict[str, Any]:
    if validate_voice_settings(
        min_silence_duration_ms=body.min_silence_duration_ms,
        interrupt_min_ms=body.interrupt_min_ms,
        interrupt_cooldown_ms=body.interrupt_cooldown_ms,
    ) == "silence":
        raise HTTPException(
            status_code=400,
            detail="静音阈值只能是 400 / 600 / 800 / 1200（毫秒）。",
        )
    try:
        return save_voice_settings(
            min_silence_duration_ms=body.min_silence_duration_ms,
            interrupt_min_ms=body.interrupt_min_ms,
            interrupt_cooldown_ms=body.interrupt_cooldown_ms,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/voiceprint/status")
def voiceprint_status_endpoint(
    context: AccountContext = Depends(require_account_principal),
) -> Dict[str, Any]:
    """声纹认人状态：只报**自己**的注册情况（主账号也看不到子账号的）。

    没模型/没注册时如实报缺什么，不编“已接入”；不触发模型下载。
    """
    from src.voice.voiceprint import voiceprint_status

    return voiceprint_status(_require_self(context))


@router.post("/voiceprint/model/download")
def voiceprint_model_download_endpoint(
    context: AccountContext = Depends(require_write_account_principal),
) -> Dict[str, Any]:
    """开始按需下载说话人特征模型（约 38MB，联网一次，之后离线可用）。

    模型不随安装包带走：装机时不下，打开声纹点一次才下；下完验大小与
    SHA-256 再落盘，来源与许可见状态里的 model_source / model_license。
    """
    from src.voice.voiceprint import start_model_download

    _require_self(context)
    return start_model_download()


@router.get("/voiceprint/model/download")
def voiceprint_model_download_status_endpoint(
    context: AccountContext = Depends(require_account_principal),
) -> Dict[str, Any]:
    """模型下载进度（started / downloaded / total / done / error）。"""
    from src.voice.voiceprint import model_download_status

    _require_self(context)
    return model_download_status()


@router.post("/voiceprint/enroll")
async def voiceprint_enroll_endpoint(
    files: list[UploadFile] = File(...),
    context: AccountContext = Depends(require_account_principal),
) -> Dict[str, Any]:
    """注册声纹：一次传 1–3 句录音（每句 1–30 秒，建议 3 句）。

    录音只用来当场提特征，提完就丢，不存音频；存下的是加密后的声纹
    特征（只存本机、只有本人能看、不进备份）。重新注册会覆盖上一次。
    """
    principal = _require_self(context)
    if not files:
        raise HTTPException(status_code=400, detail="注册至少要录 1 句。")
    if len(files) > 3:
        raise HTTPException(status_code=400, detail="一次最多录 3 句，多了请分两次注册（后一次会覆盖前一次）。")
    uploads = [
        (await _read_capped_audio(upload), upload.filename or "recording.wav")
        for upload in files
    ]
    try:
        return await _run_voice_blocking(_enroll_sync, principal, uploads)
    except EngineUnavailableError as exc:
        raise HTTPException(
            status_code=503,
            detail={"message": exc.detail, "install_hint": exc.install_hint},
        ) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/voiceprint/verify")
async def voiceprint_verify_endpoint(
    file: UploadFile = File(...),
    context: AccountContext = Depends(require_account_principal),
) -> Dict[str, Any]:
    """验证一下：这段声音是不是你本人（返回认没认出、分数与阈值）。

    只在设置里手动点“验证一下”时用，不做登录验身；分数是余弦相似度，
    不是概率；没注册时明确说没注册，不瞎猜。
    """
    principal = _require_self(context)
    data = await _read_capped_audio(file)
    try:
        return await _run_voice_blocking(
            _verify_sync, principal, data,
            file.filename or "recording.wav")
    except EngineUnavailableError as exc:
        raise HTTPException(
            status_code=503,
            detail={"message": exc.detail, "install_hint": exc.install_hint},
        ) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/voiceprint/calibrate")
def voiceprint_calibrate_endpoint(
    context: AccountContext = Depends(require_account_principal),
) -> Dict[str, Any]:
    """用已存的注册样本重算比对阈值（觉得认得不准时点一次）。"""
    from src.voice.voiceprint import calibrate

    principal = _require_self(context)
    try:
        return calibrate(principal)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.delete("/voiceprint/enroll")
def voiceprint_delete_endpoint(
    context: AccountContext = Depends(require_write_account_principal),
) -> Dict[str, Any]:
    """删除自己的声纹注册：记录与密文一起删，真没了（没有回收站）。"""
    from src.voice.voiceprint import delete_enrollment

    principal = _require_self(context)
    return {"deleted": bool(delete_enrollment(principal))}


@router.get("/wake/status")
def wake_status_endpoint() -> Dict[str, Any]:
    """唤醒词“贾维斯”状态：KWS 模型接通情况、监听开关与最近唤醒事件（见 src/voice/wake.py）。"""
    from src.voice.wake import wake_status

    return wake_status()


@router.post("/wake/model/download")
def wake_model_download_endpoint(
    _: str = Depends(require_write_principal),
) -> Dict[str, Any]:
    """开始下载 Vosk 小模型（约 44MB，联网一次；老路，唤醒已不再走 Vosk）。"""
    from src.voice.wake import start_small_model_download

    return start_small_model_download()


class WakeListeningBody(BaseModel):
    enabled: bool = Field(description="常驻监听开还是关（默认关；开要先有 KWS 模型）。")


@router.post("/wake/listening")
def wake_listening_endpoint(
    body: WakeListeningBody,
    _: str = Depends(require_write_principal),
) -> Dict[str, Any]:
    """常驻监听开关：开要先有引擎与模型（没有就原样报缺什么，不瞎开）。"""
    from src.voice.wake import set_listening_enabled

    return set_listening_enabled(body.enabled)


@router.post("/wake/kws-model/download")
def wake_kws_model_download_endpoint(
    _: str = Depends(require_write_principal),
) -> Dict[str, Any]:
    """开始下载 KWS 唤醒模型（约 32MB，联网一次；下完验大小与 SHA-256 再解压）。"""
    from src.voice.wake import start_kws_model_download

    return start_kws_model_download()


@router.get("/wake/kws-model/download")
def wake_kws_model_download_status_endpoint() -> Dict[str, Any]:
    """KWS 唤醒模型下载进度（不触发下载）。"""
    from src.voice.wake import kws_download_status

    return kws_download_status()


@router.post("/wake/check")
async def wake_check_endpoint(file: UploadFile = File(...)) -> Dict[str, Any]:
    """验证一下：这段录音里有没有“贾维斯”（设置里真人声验证用；不存音频）。

    没引擎/没模型时 503 并说清缺什么；录音太短/太轻/格式不对时 400 并说原因。
    """
    from src.voice.wake import check_recording

    data = await _read_capped_audio(file)
    try:
        return await _run_voice_blocking(
            check_recording, data, file.filename or "recording.wav")
    except EngineUnavailableError as exc:
        raise HTTPException(
            status_code=503,
            detail={"message": exc.detail, "install_hint": exc.install_hint},
        ) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/turns")
def list_voice_turns(
    conversation_id: str = "",
    context: AccountContext = Depends(require_account_principal),
) -> Dict[str, Any]:
    """查一个会话最近的语音轮次诊断记录（验收对表用）。

    轮次含转写全文且无 owner 记录（backend-five22）：只给 root，
    非 root 中性空形，不泄漏他人会话转写/计数。"""
    if not context.is_root:
        return {"turns": [], "count": 0}
    from src.voice.turns import list_turns

    turns = list_turns(conversation_id)
    return {"turns": turns, "count": len(turns)}


# ---- 语音深化（2026-12-19 后端建议 D 分片 A）----
# 说话人分离 sherpa-onnx 唯一权威（模型缺失诚实 503，不猜）；
# 实时字幕段 faster-whisper 真实段界 + pysubs2 出 SRT/VTT；
# 翻译走既有模型网关唯一权威（未配置真实模型诚实 503，不编）。
# 三面同走人类主权闸门（挂载层）+ 写账号 + Space membership 校验。


def _voice_deep_error(exc: Exception) -> HTTPException:
    if isinstance(exc, HTTPException):
        return exc
    if isinstance(exc, EngineUnavailableError):
        return HTTPException(
            status_code=503,
            detail={"message": exc.detail, "install_hint": exc.install_hint},
        )
    if isinstance(exc, ValueError):
        return HTTPException(status_code=400, detail=error_text_or_neutral(
            str(exc), "语音处理失败，请重新录一段再试。"))
    logger.warning("voice deep failed: %s", exc, exc_info=True)
    return HTTPException(
        status_code=502, detail="语音处理失败，请重新录一段再试。"
    )


@router.get("/deep/status")
def voice_deep_status(
    context: AccountContext = Depends(require_account_principal),
) -> Dict[str, Any]:
    """语音深化可用状态：分离/字幕/翻译各报各的，不合并造假。"""
    from src.voice.diarization import diarization_status
    from src.voice.stt import stt_status

    stt = status_section_or_empty(stt_status())
    return {
        "diarization": status_section_or_empty(diarization_status()),
        "subtitles": {
            "available": listening_flag(stt.get("faster_whisper_installed")),
            "engine": "faster-whisper+pysubs2",
            "note": "字幕段来自 faster-whisper 真实段界，SRT/VTT 由 pysubs2 生成。",
        },
        "translation": {
            "tier": "model-gateway",
            "note": "翻译走已配置的真实模型（员工绑定/全局默认）；未配置时诚实不可用，离线翻译未装不宣称。",
        },
    }


@router.post("/transcribe/segments")
async def voice_transcribe_segments(
    file: UploadFile = File(...),
    language: str = "zh",
    diarize: bool = False,
    context: AccountContext = Depends(require_write_account_principal),
) -> Dict[str, Any]:
    """录音 -> 带时间戳字幕段 + SRT/VTT；diarize=true 时附说话人。"""
    from src.voice.diarization import assign_speakers, diarize_audio
    from src.voice.stt import transcribe_segments
    from src.voice.subtitles import segments_to_srt, segments_to_vtt

    data = await _read_capped_audio(file)
    try:
        result = await _run_voice_blocking(
            transcribe_segments, data, file.filename or "recording.webm", language
        )
        segments = segments_container_or_raise(
            getattr(result, "segments", None))
        if diarize:
            turns = await _run_voice_blocking(diarize_audio, data)
            segments = segments_container_or_raise(
                await _run_voice_blocking(assign_speakers, segments, turns))
        judged_segments = []
        for seg in segments:
            segment_shape_or_raise(seg)
            start, end = turn_bounds_or_raise(seg.start, seg.end)
            judged_segments.append({
                "start": start, "end": end,
                "text": plain_text_or_empty(seg.text),
                "speaker": speaker_index_or_none(
                    getattr(seg, "speaker", None)),
            })
        return {
            "text": result_text_or_empty(getattr(result, "text", None)),
            "language": label_or_empty(getattr(result, "language", None)),
            "engine": label_or_empty(getattr(result, "engine", None)),
            "model": label_or_empty(getattr(result, "model", None)),
            "segments": judged_segments,
            "srt": segments_to_srt(segments),
            "vtt": segments_to_vtt(segments),
        }
    except Exception as exc:  # noqa: BLE001 - 统一人话映射
        raise _voice_deep_error(exc) from exc


@router.post("/diarize")
async def voice_diarize(
    file: UploadFile = File(...),
    num_speakers: int = -1,
    context: AccountContext = Depends(require_write_account_principal),
) -> Dict[str, Any]:
    """录音 -> 说话人轮次（sherpa-onnx；模型缺失 503 不猜）。"""
    from src.voice.diarization import diarize_audio

    data = await _read_capped_audio(file)
    try:
        turns = await _run_voice_blocking(diarize_audio, data, num_speakers)
    except Exception as exc:  # noqa: BLE001
        raise _voice_deep_error(exc) from exc
    judged_turns = []
    try:
        raw_turns = segments_container_or_raise(turns)
    except Exception as exc:  # noqa: BLE001
        raise _voice_deep_error(exc) from exc
    for t in raw_turns:
        try:
            start, end = turn_bounds_or_raise(
                getattr(t, "start", None), getattr(t, "end", None))
        except Exception as exc:  # noqa: BLE001
            raise _voice_deep_error(exc) from exc
        speaker = speaker_index_or_none(getattr(t, "speaker", None))
        if speaker is None:
            raise HTTPException(
                status_code=502, detail="语音处理失败，请重新录一段再试。")
        judged_turns.append(
            {"start": start, "end": end, "speaker": speaker})
    return {
        "engine": "sherpa-onnx",
        "turns": judged_turns,
        "speaker_count": len({t["speaker"] for t in judged_turns}),
    }


class VoiceTranslateRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=5000)
    target_language: str = Field(..., min_length=1, max_length=50)
    source_language: str = Field(default="auto", max_length=50)
    agent_id: str = Field(default="", max_length=200)
    space_id: str = Field(default="", max_length=200)


@router.post("/translate")
async def voice_translate(
    body: VoiceTranslateRequest,
    context: AccountContext = Depends(require_write_account_principal),
) -> Dict[str, Any]:
    """文本翻译（模型网关档；凭证只经 Model Hub 引用，不出网关）。"""
    from src.voice.translate import translate_text

    _validated_voice_space_id(context, body.space_id)
    try:
        result = await _run_voice_blocking(
            translate_text,
            body.text, body.target_language, body.source_language, body.agent_id,
        )
    except Exception as exc:  # noqa: BLE001
        raise _voice_deep_error(exc) from exc
    return {
        "text": result_text_or_empty(getattr(result, "text", None)),
        "source_language": label_or_empty(
            getattr(result, "source_language", None)),
        "target_language": label_or_empty(
            getattr(result, "target_language", None)),
        "tier": label_or_empty(getattr(result, "tier", None)),
        "model": label_or_empty(getattr(result, "model", None)),
    }
