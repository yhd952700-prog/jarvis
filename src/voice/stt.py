"""语音转文字（STT）：faster-whisper 首选，whisper.cpp 作后路。

判定（模型名/语言回落、录音后缀/空/大小门、stt_status 引擎选取/
hint/note、分派与不可用拒绝、带时间戳段门、模型加载失败分类、
段收集过滤/时间钳制、PyAV 回落判定、whisper.cpp 模型门/返回码）
唯一权威是 TS 核心 ``sidecar/src/stt-judgement.ts``（IPC
``voice.stt``，global_legacy 信封，双引擎第 185 批 A）；本模块旧
判定已删，只做适配：按旧序探针提取 typed facts（探针布尔、计数、
长度、关键词存在标志），录音字节/转写文本/文件名/模型名/路径
本地回填不进 IPC，探针异常按 TS 选定来源旧序本地重抛，核心
不可用 fail-closed 绝不编造状态/转写。faster-whisper /
whisper.cpp 识别数据面留 Python。

模型文件**不在代码仓里**：默认模型 ``small``（中文够用，约 466MB），
第一次转写时 faster-whisper 自动从 Hugging Face 下载到
``<数据目录>/voice/models/``，之后完全离线。嫌大可用
``JARVIS_STT_MODEL=tiny``（约 75MB，中文准确率明显下降）或
``base``（约 145MB）；模型名就是 faster-whisper / Whisper 官方的
模型名（tiny/base/small/medium/large-v3）。

whisper.cpp 后路：本机装好 ``whisper-cli``（或旧名 ``main``）且
``JARVIS_WHISPER_CPP_MODEL`` 指向 ``.bin`` 模型文件时才可用；
faster-whisper 可用时永远不走这条路。
"""

from __future__ import annotations

import importlib.util
import math
import os
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Optional

from src.common.atomic_write import (
    atomic_write_bytes, read_bounded_bytes, read_bounded_text)
from src.common.engines import EngineUnavailableError, data_dir
from src.common.env_parse import sanitize_no_proxy_env as _sanitize_no_proxy
from src.voice.settings import vad_min_silence_ms

#: 单条录音上限：25MB，约 25 分钟 16kHz 单声道 wav；再长请分段发。
#: 上限值作 typed fact 进 TS 核心比较（monkeypatch 面保留）。
MAX_AUDIO_BYTES = 25 * 1024 * 1024

#: 接受的录音后缀（浏览器 MediaRecorder 常出 webm/opus，手机常出 m4a）。
AUDIO_SUFFIXES = frozenset(
    {".wav", ".mp3", ".m4a", ".ogg", ".webm", ".flac", ".aac", ".opus"}
)

#: 默认模型：small。tiny 省空间但中文错得多；medium/large 更准但更慢。
DEFAULT_MODEL = "small"

_FASTER_WHISPER_HINT = (
    "语音识别还没装好：先装 faster-whisper（pip install faster-whisper），"
    "首次使用会自动下载 small 模型（约 466MB，需联网一次，之后离线可用）；"
    "也可以改用更小的模型：设置环境变量 JARVIS_STT_MODEL=tiny。"
)
_WHISPER_CPP_HINT = (
    "语音识别还没装好：装 faster-whisper（pip install faster-whisper），"
    "或在本机装 whisper.cpp 并把 JARVIS_WHISPER_CPP_MODEL 指向模型文件。"
)

_MISSING = object()


def _judge(params: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine import stt_judgement as _core

    return _core.judge("stt", params)


def _raise_if(verdict: dict[str, Any], errors: dict[str, Any]) -> None:
    if verdict.get("action") == "raise":
        raise errors[verdict["source"]]


@dataclass(frozen=True)
class TranscribeResult:
    """一次转写的结果：只含模型真实输出，不补、不猜。"""

    text: str
    language: str
    engine: str  # "faster-whisper" | "whisper.cpp"
    model: str


@dataclass(frozen=True)
class TranscriptSegment:
    """带时间戳的一段转写（实时字幕/说话人对齐的共同货币）。

    ``start``/``end`` 为秒（模型真实输出）；``speaker`` 为说话人
    分离结果的编号，未分离时为 ``None``——绝不猜说话人。
    """

    start: float
    end: float
    text: str
    speaker: Optional[int] = None


@dataclass(frozen=True)
class SegmentedTranscribeResult:
    """分段转写结果：段列表 + 全文（段文本拼接，与整段转写同口径）。"""

    segments: tuple
    text: str
    language: str
    engine: str
    model: str


def _normalize_facts(get_raw, get_default):
    """旧式 ``(raw or default).strip() or default`` 的探针提取：
    按旧序探 raw 真值/strip/结果真值，异常按来源登记，选哪边
    由 TS 核心判定，值本地回填。"""
    errors: dict[str, Any] = {}
    stripped = None
    default_value = _MISSING
    try:
        raw = get_raw()
        chosen = raw if bool(raw) else get_default()
        if chosen is not raw:
            default_value = chosen
        stripped = chosen.strip()
        stripped_truthy = bool(stripped)
    except BaseException as exc:  # noqa: BLE001 - TS selects re-raise
        errors["normalize"] = exc
        stripped_truthy = False
    facts = {
        "error_source": "normalize" if errors else None,
        "stripped_truthy": stripped_truthy,
    }
    return facts, stripped, default_value, errors


def stt_model_name() -> str:
    facts, stripped, default_value, errors = _normalize_facts(
        lambda: os.environ.get("JARVIS_STT_MODEL"),
        lambda: DEFAULT_MODEL,
    )
    verdict = _judge({"phase": "normalize", **facts})
    _raise_if(verdict, errors)
    if verdict["action"] == "use_stripped":
        return stripped
    return DEFAULT_MODEL if default_value is _MISSING else default_value


def _normalize_language(language: str) -> str:
    facts, stripped, _default, errors = _normalize_facts(
        lambda: language, lambda: "zh")
    verdict = _judge({"phase": "normalize", **facts})
    _raise_if(verdict, errors)
    if verdict["action"] != "use_stripped":
        return "zh"
    # 形式判定归 locale_value 唯一权威：zh-CN/EN 归一主子标签，
    # 垃圾形式落默认，不原样递给引擎（language-sweep 2026-12-26）。
    from src.common.locale_value import stt_language_or_default

    return stt_language_or_default(stripped)


def stt_model_dir() -> Path:
    return data_dir() / "voice" / "models"


def _check_audio(data: bytes, filename: str) -> str:
    errors: dict[str, Any] = {}
    facts: dict[str, Any] = {"phase": "check_audio"}
    suffix = None
    joined = None
    try:
        suffix = Path(filename or "").suffix.lower()
    except BaseException as exc:  # noqa: BLE001 - TS selects re-raise
        errors["suffix"] = exc
        facts["suffix_error"] = "suffix"
    if not errors:
        facts["suffix_present"] = bool(suffix)
        if facts["suffix_present"]:
            try:
                facts["suffix_allowed"] = bool(suffix in AUDIO_SUFFIXES)
            except BaseException as exc:  # noqa: BLE001
                errors["membership"] = exc
                facts["membership_error"] = "membership"
            if facts.get("suffix_allowed") is False:
                try:
                    joined = " / ".join(sorted(AUDIO_SUFFIXES))
                except BaseException as exc:  # noqa: BLE001
                    errors["format"] = exc
                    facts["format_error"] = "format"
    if not errors and facts.get("suffix_allowed") is not False:
        len_a = None
        try:
            len_a = len(data)
            facts["len_a"] = len_a
        except BaseException as exc:  # noqa: BLE001
            errors["len"] = exc
            facts["len_error"] = "len"
        if len_a:
            try:
                len_b = len(data)
                facts["len_b"] = len_b
            except BaseException as exc:  # noqa: BLE001
                errors["len_b"] = exc
                facts["len_b_error"] = "len_b"
                len_b = None
            if len_b is not None:
                max_value = MAX_AUDIO_BYTES
                over = None
                if type(max_value) in (int, bool) or (
                    type(max_value) is float
                    and math.isfinite(max_value)
                ):
                    facts["max"] = max_value
                    over = len_b > max_value
                else:
                    try:
                        over = bool(len_b > max_value)
                        facts["local_over"] = over
                    except BaseException as exc:  # noqa: BLE001
                        errors["compare"] = exc
                        facts["compare_error"] = "compare"
                if over:
                    try:
                        facts["len_c"] = len(data)
                    except BaseException as exc:  # noqa: BLE001
                        errors["len_c"] = exc
                        facts["len_c_error"] = "len_c"
    verdict = _judge(facts)
    _raise_if(verdict, errors)
    action = verdict["action"]
    if action == "raise_suffix":
        raise ValueError(
            verdict["prefix"] + suffix + verdict["middle"] + joined)
    if action == "raise_empty":
        raise ValueError(verdict["message"])
    if action == "raise_too_big":
        raise ValueError(
            verdict["prefix"] + str(verdict["mb"])
            + verdict["suffix_text"])
    return suffix if verdict["suffix_source"] == "suffix" \
        else verdict["suffix"]


def _faster_whisper_available() -> bool:
    # find_spec, never a real import: faster_whisper pulls in the
    # ctranslate2 native extension, and a first DLL load on Windows
    # can hold the GIL for minutes (Defender/cold load), freezing the
    # whole gateway from a mere status endpoint (2026-12-24 L06 run
    # 51649606731). The real import happens on first transcription,
    # where a broken install still errors honestly. Cached: package
    # presence does not change inside a process.
    # Already-loaded first (ci-ck 2026-12-24, run 51663195170
    # shard4): a module in sys.modules has finished importing, so
    # it is present (None entry = import explicitly blocked). This
    # lookup imports nothing, and avoids find_spec raising
    # ValueError for a loaded module without __spec__, which was
    # swallowed as False and misreported a loaded/injected engine
    # as not installed, masking the real download error (e.g. a
    # rate-limited model download) behind the install hint.
    if "faster_whisper" in sys.modules:
        return sys.modules["faster_whisper"] is not None
    global _faster_whisper_cached
    if _faster_whisper_cached is None:
        try:
            _faster_whisper_cached = (
                importlib.util.find_spec("faster_whisper") is not None)
        except Exception:
            _faster_whisper_cached = False
    return _faster_whisper_cached


_faster_whisper_cached: Optional[bool] = None
_whisper_cpp_cached: Optional[str] = None
_whisper_cpp_probed = False


def _whisper_cpp_binary() -> Optional[str]:
    # Cached: shutil.which rescans every PATH entry per status hit;
    # on Windows that is dozens of filesystem probes per poll.
    global _whisper_cpp_cached, _whisper_cpp_probed
    if not _whisper_cpp_probed:
        _whisper_cpp_probed = True
        for name in ("whisper-cli", "whisper-cpp", "main"):
            path = shutil.which(name)
            if path:
                _whisper_cpp_cached = path
                break
    return _whisper_cpp_cached


def stt_status() -> dict:
    """语音识别可用状态（给 GET /v1/voice/status 用，不触发下载）。"""
    errors: dict[str, Any] = {}
    facts: dict[str, Any] = {"phase": "status"}
    faster = None
    cpp = None
    model_dir = None
    model_ready = None
    stripped = None
    default_value = _MISSING
    model_dir_str = None

    def probe(source, fn):
        try:
            return fn(), True
        except BaseException as exc:  # noqa: BLE001 - TS selects
            errors[source] = exc
            facts["error_source"] = source
            return None, False

    faster, ok = probe("faster", _faster_whisper_available)
    if ok:
        cpp, ok = probe("cpp", _whisper_cpp_binary)
    if ok:
        facts["faster"], ok = probe("faster_bool", lambda: bool(faster))
    if ok and not facts["faster"]:
        facts["cpp_present"], ok = probe("cpp_bool", lambda: bool(cpp))
    elif ok:
        facts["cpp_present"] = False
    if ok:
        model_dir, ok = probe("model_dir", stt_model_dir)
    if ok:
        # 模型是否已在本地：目录里有非空文件才算下好。available
        # 只说引擎装没装，model_ready 单说模型——首次使用要联网
        # 下载这件事不许藏。
        def _ready():
            return model_dir.is_dir() and any(
                path.is_file() and path.stat().st_size > 0
                for path in model_dir.rglob("*")
            )

        model_ready, ok = probe("model_ready", _ready)
    if ok:
        facts["model_ready"], ok = probe(
            "model_ready_bool", lambda: bool(model_ready))
    if ok:
        norm_facts, stripped, default_value, norm_errors = \
            _normalize_facts(
                lambda: os.environ.get("JARVIS_STT_MODEL"),
                lambda: DEFAULT_MODEL,
            )
        facts["model_stripped_truthy"] = norm_facts["stripped_truthy"]
        if norm_errors:
            errors.update(norm_errors)
            facts["error_source"] = "normalize"
            ok = False
    if ok:
        model_dir_str, ok = probe(
            "model_dir_str", lambda: str(model_dir))
    verdict = _judge(facts)
    _raise_if(verdict, errors)
    model = stripped if verdict["model_source"] == "use_stripped" \
        else (DEFAULT_MODEL if default_value is _MISSING
              else default_value)
    return {
        "available": verdict["available"],
        "engine": verdict["engine"],
        "model": model,
        "model_ready": model_ready,
        "model_dir": model_dir_str,
        "faster_whisper_installed": faster,
        "whisper_cpp_binary": cpp,
        "install_hint": "" if verdict["hint_source"] == "empty"
        else _FASTER_WHISPER_HINT,
        "note": verdict["note"],
    }


def transcribe_audio(data: bytes, filename: str, language: str = "zh") -> TranscribeResult:
    """录音字节 -> 文字。引擎缺失时抛 :class:`EngineUnavailableError`。"""
    from src.common.voice_shape_value import (
        language_input_or_raise, recording_bytes_or_raise,
        recording_filename_or_default)
    data = recording_bytes_or_raise(data)
    filename = recording_filename_or_default(filename)
    language = language_input_or_raise(language)
    suffix = _check_audio(data, filename)
    lang = _normalize_language(language)
    errors: dict[str, Any] = {}
    facts: dict[str, Any] = {"phase": "dispatch"}
    cpp = None
    try:
        facts["faster"] = bool(_faster_whisper_available())
    except BaseException as exc:  # noqa: BLE001 - TS selects re-raise
        errors["faster"] = exc
        facts["error_source"] = "faster"
    if not errors and not facts["faster"]:
        try:
            cpp = _whisper_cpp_binary()
            facts["cpp_present"] = bool(cpp)
        except BaseException as exc:  # noqa: BLE001
            errors["cpp"] = exc
            facts["error_source"] = "cpp"
    verdict = _judge(facts)
    _raise_if(verdict, errors)
    if verdict["action"] == "faster":
        return _transcribe_faster_whisper(data, suffix, lang)
    if verdict["action"] == "cpp":
        return _transcribe_whisper_cpp(data, suffix, lang, cpp)
    raise EngineUnavailableError(
        verdict["message"], _WHISPER_CPP_HINT)


def _model_load_error(exc: Exception, model_name: str) -> EngineUnavailableError:
    """模型下载/加载失败 → 人话 503（验收 D3）。

    首次使用要从 Hugging Face 下载模型：限流（429）、断网、本地缓存
    不完整（LocalEntryNotFoundError）都不是服务端故障，不许以通用
    500 + 追踪编号甩给用户。原始异常只进日志（调用方 logger），
    这里只给可行动的人话。分类与文案判定在 TS 核心；异常原文
    不进 IPC，只送关键词存在标志。
    """
    errors: dict[str, Any] = {}
    facts: dict[str, Any] = {"phase": "model_load_error", "keys": {}}
    try:
        text = f"{type(exc).__name__}: {exc}".lower()
    except BaseException as probe_exc:  # noqa: BLE001 - TS selects
        errors["format"] = probe_exc
        facts["error_source"] = "format"
        text = ""
    if not errors:
        facts["keys"] = {
            "k429": "429" in text,
            "rate_limit": "rate limit" in text,
            "too_many_requests": "too many requests" in text,
            "localentrynotfound": "localentrynotfound" in text,
            "connection": "connection" in text,
            "timeout": "timeout" in text,
            "timed_out": "timed out" in text,
            "network": "network" in text,
            "name_resolution": "name resolution" in text,
            "offline": "offline" in text,
        }
    verdict = _judge(facts)
    _raise_if(verdict, errors)
    detail = verdict["prefix"] + f"{model_name}" \
        + verdict["suffix_text"]
    return EngineUnavailableError(detail, verdict["hint"])


def transcribe_segments(
    data: bytes, filename: str, language: str = "zh"
) -> SegmentedTranscribeResult:
    """录音字节 -> 带时间戳分段（字幕/说话人对齐用）。

    只有 faster-whisper 路给得出真实段级时间戳；whisper.cpp 后路
    当前以 ``--no-timestamps`` 调用、拿不到段界——诚实报不可用，
    绝不按字数均分时间冒充字幕段。
    """
    from src.common.voice_shape_value import (
        language_input_or_raise, recording_bytes_or_raise,
        recording_filename_or_default)
    data = recording_bytes_or_raise(data)
    filename = recording_filename_or_default(filename)
    language = language_input_or_raise(language)
    suffix = _check_audio(data, filename)
    lang = _normalize_language(language)
    errors: dict[str, Any] = {}
    facts: dict[str, Any] = {"phase": "segments_gate"}
    try:
        facts["faster"] = bool(_faster_whisper_available())
    except BaseException as exc:  # noqa: BLE001 - TS selects re-raise
        errors["faster"] = exc
        facts["error_source"] = "faster"
    verdict = _judge(facts)
    _raise_if(verdict, errors)
    if verdict["action"] != "ok":
        raise EngineUnavailableError(
            verdict["message"], _FASTER_WHISPER_HINT)
    return _transcribe_faster_whisper_segments(data, suffix, lang)


def _transcribe_faster_whisper(data: bytes, suffix: str, language: str) -> TranscribeResult:
    result = _transcribe_faster_whisper_segments(data, suffix, language)
    return TranscribeResult(
        text=result.text, language=result.language,
        engine=result.engine, model=result.model,
    )


def _transcribe_faster_whisper_segments(
    data: bytes, suffix: str, language: str
) -> SegmentedTranscribeResult:
    from faster_whisper import WhisperModel

    _sanitize_no_proxy()
    model_name = stt_model_name()
    model_dir = stt_model_dir()
    model_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp:
        tmp.write(data)
        tmp_path = tmp.name
    try:
        # CPU + int8：普通 Windows 笔记本能跑；有显卡的用户以后可改 device="cuda"。
        try:
            model = WhisperModel(
                model_name, device="cpu", compute_type="int8",
                download_root=str(model_dir),
            )
        except Exception as exc:  # noqa: BLE001 - 下载/加载失败转人话 503
            raise _model_load_error(exc, model_name) from exc
        try:
            # 防静音幻觉（7-5 §5.1）：VAD 过滤 + 不以前文为条件，否则
            # Whisper 会在静音段编出“谢谢”类的话；min_silence 取设置值
            # （默认 800ms，设置里 400/600/800/1200 四档按真机实测调）。
            segments, info = model.transcribe(
                tmp_path,
                language=language,
                vad_filter=True,
                vad_parameters={"min_silence_duration_ms": vad_min_silence_ms(), "speech_pad_ms": 400},
                condition_on_previous_text=False,
            )
            collected = _collect_segments(segments)
            text = "".join(seg.text for seg in collected).strip()
        except TypeError as exc:
            # faster-whisper 1.2.1 的文件解码走 PyAV；实测 av 19 会因
            # ``metadata_errors`` 参数被删而抛 TypeError。wav 可以不走 av：
            # 标准库读 PCM、重采样到 16k 后直接把数组交给模型。
            errors: dict[str, Any] = {}
            facts: dict[str, Any] = {"phase": "type_error_fallback"}
            try:
                facts["has_metadata_errors"] = \
                    "metadata_errors" in str(exc)
                facts["suffix_is_wav"] = bool(suffix == ".wav")
            except BaseException as probe_exc:  # noqa: BLE001
                errors["probe"] = probe_exc
                facts["error_source"] = "probe"
            verdict = _judge(facts)
            _raise_if(verdict, errors)
            if verdict["action"] == "reraise":
                raise
            if verdict["action"] == "raise_runtime":
                raise RuntimeError(verdict["message"]) from exc
            collected, lang = _transcribe_wav_array(model, tmp_path, language)
            return SegmentedTranscribeResult(
                segments=tuple(collected),
                text="".join(seg.text for seg in collected).strip(),
                language=lang, engine="faster-whisper", model=model_name,
            )
        errors = {}
        facts = {"phase": "result_language"}
        info_language = None
        try:
            info_language = info.language
            facts["info_language_truthy"] = bool(info_language)
        except BaseException as probe_exc:  # noqa: BLE001
            errors["info_language"] = probe_exc
            facts["error_source"] = "info_language"
        verdict = _judge(facts)
        _raise_if(verdict, errors)
        return SegmentedTranscribeResult(
            segments=tuple(collected),
            text=text,
            language=info_language
            if verdict["language_source"] == "info" else language,
            engine=verdict["engine"],
            model=model_name,
        )
    finally:
        try:
            os.unlink(tmp_path)
        except OSError:
            pass


def _encode_num(value: float):
    if math.isinf(value):
        return "inf" if value > 0 else "-inf"
    if math.isnan(value):
        return "nan"
    return value


def _decode_num(value) -> float:
    if value == "inf":
        return math.inf
    if value == "-inf":
        return -math.inf
    if value == "nan":
        return math.nan
    return float(value)


def _collect_segments(segments) -> list:
    """faster-whisper 段生成器 -> TranscriptSegment 列表（真实段界）。
    过滤与时间钳制判定在 TS 核心；段文本本地回填不进 IPC。"""
    errors: dict[str, Any] = {}
    facts_list: list = []
    texts: list = []
    error_at = -1
    iterator = iter(segments)
    index = 0
    while True:
        try:
            seg = next(iterator)
        except StopIteration:
            break
        except BaseException as exc:  # noqa: BLE001 - TS selects
            errors["collect"] = exc
            error_at = index
            break
        try:
            text = str(getattr(seg, "text", "") or "")
            keep = bool(text.strip())
            if keep:
                start_value = float(getattr(seg, "start", 0.0) or 0.0)
                raw_end = getattr(seg, "end", _MISSING)
                end_value = None if raw_end is _MISSING \
                    or not raw_end else float(raw_end)
        except BaseException as exc:  # noqa: BLE001
            errors["collect"] = exc
            error_at = index
            facts_list.append({"keep": False})
            texts.append("")
            break
        texts.append(text)
        if keep:
            facts_list.append({
                "keep": True,
                "start": _encode_num(start_value),
                "end": None if end_value is None
                else _encode_num(end_value),
            })
        else:
            facts_list.append({"keep": False})
        index += 1
    verdict = _judge({
        "phase": "collect",
        "facts": facts_list,
        "error_at": error_at,
        "error_source": "collect" if errors else None,
    })
    _raise_if(verdict, errors)
    return [
        TranscriptSegment(
            start=_decode_num(item["start"]),
            end=_decode_num(item["end"]),
            text=texts[item["index"]],
        )
        for item in verdict["kept"]
    ]


def _transcribe_wav_array(model, wav_path: str, language: str) -> tuple:
    """wav 文件 -> (段列表, 语言)：唯一解码权威出 16k 数组喂模型，绕开
    faster-whisper 内部 PyAV 路径（av 19 metadata_errors 不兼容时）。
    旧手写标准库解码 + 线性插值已删。"""
    from src.voice.audio_decode import decode_to_16k_mono

    pcm = decode_to_16k_mono(read_bounded_bytes(wav_path, MAX_AUDIO_BYTES))
    segments, info = model.transcribe(
        pcm,
        language=language,
        vad_filter=True,
        vad_parameters={"min_silence_duration_ms": vad_min_silence_ms(), "speech_pad_ms": 400},
        condition_on_previous_text=False,
    )
    return _collect_segments(segments), info.language or language


def _transcribe_whisper_cpp(
    data: bytes, suffix: str, language: str, binary: str
) -> TranscribeResult:
    errors: dict[str, Any] = {}
    facts: dict[str, Any] = {"phase": "whisper_gate"}
    model_path = None
    try:
        model_path = (os.environ.get("JARVIS_WHISPER_CPP_MODEL")
                      or "").strip()
        facts["path_present"] = bool(model_path)
        if facts["path_present"]:
            facts["is_file"] = bool(Path(model_path).is_file())
    except BaseException as exc:  # noqa: BLE001 - TS selects re-raise
        errors["gate"] = exc
        facts["error_source"] = "gate"
    verdict = _judge(facts)
    _raise_if(verdict, errors)
    if verdict["action"] != "ok":
        raise EngineUnavailableError(
            verdict["message"], verdict["hint"])
    with tempfile.TemporaryDirectory() as tmpdir:
        audio_path = Path(tmpdir) / f"input{suffix}"
        atomic_write_bytes(audio_path, data)
        out_prefix = str(Path(tmpdir) / "out")
        proc = subprocess.run(
            [binary, "-m", model_path, "-f", str(audio_path), "-l", language,
             "-otxt", "-of", out_prefix, "--no-timestamps"],
            capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=600,
        )
        errors = {}
        facts = {"phase": "whisper_result",
                 "returncode": proc.returncode}
        stderr_tail = ""
        txt_path = Path(out_prefix + ".txt")
        try:
            if proc.returncode != 0:
                stderr_tail = (proc.stderr or "").strip()[-500:]
            else:
                facts["txt_present"] = bool(txt_path.is_file())
        except BaseException as exc:  # noqa: BLE001
            errors["result"] = exc
            facts["error_source"] = "result"
        verdict = _judge(facts)
        _raise_if(verdict, errors)
        if verdict["action"] == "raise_runtime":
            raise RuntimeError(verdict["prefix"] + stderr_tail)
        text = read_bounded_text(txt_path).strip() \
            if verdict["text_source"] == "file" else ""
        return TranscribeResult(
            text=text, language=language, engine=verdict["engine"],
            model=Path(model_path).name,
        )
