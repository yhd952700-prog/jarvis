"""语音残留面形状判定唯一权威（voice-check 2026-12-26）。

只判形状，不判业务：声纹 principal 须真文本（容器原
AttributeError 漏出）、注册 clips 须 (样本, 文件名) 二元组
列表且样本一维有限真数字（裸串原逐字拆/解包报错、二维原误报
太短、NaN 原进特征提取）、标定相似度须列表（None 原 TypeError
崩、裸串原逐字读）、解码文件名/数据须真路径/真字节（容器原
TypeError 漏出）、说话人轮次/字幕段的文本/时间/说话人编号须
真形状（容器文本原 repr 进字幕、bool/float/负数说话人原变错
标签、bool/字符串时间原强转）。清洗/排序/重叠/阈值等业务判定
仍归 TS 核与各模块，本模块不复制；样本一维判定委托
audio_value 唯一权威。
"""
from __future__ import annotations

from src.common.policy_value import UNSAFE_TEXT_CATEGORIES

import math
import os
import pathlib
import re
import unicodedata
from typing import Any

from src.common.audio_value import audio_path_or_raise, wav_samples_or_raise
from src.common.failure_value import (
    failure_multiline_text_or_empty,
    failure_space_or_none,
)
from src.common.restart_value import judged_flag
from src.common.policy_value import safe_attr as _safe_attr
from src.common.policy_value import int_in_range_or_none
from src.common.policy_value import CONTROL_LINE_PARAGRAPH_SEPARATOR_CATEGORIES

#: 注册句数上限：建议 2-3 句，超量只会堆内存提特征。
MAX_ENROLL_CLIPS = 10
#: 说话人编号上限：分离人数远低于此，防天文编号进标签。
MAX_SPEAKER_INDEX = 10_000
#: Recording bytes cap, aligned with stt.MAX_AUDIO_BYTES (25MiB);
#: unbounded bytes materialised whole before downstream caps.
MAX_RECORDING_BYTES = 25 * 1024 * 1024


_ENCODED_IDENTITY = re.compile(r"%[0-9a-fA-F]{2}")


def _bad_text(text: str) -> bool:
    """Secret-shaped / bidi / surrogate / control text never rides."""
    from src.common.session_value import secret_shaped_text

    if secret_shaped_text(text):
        return True
    # Separator-split secret (s.k-…/ghp/…) is the same secret
    # and rode wake/transcript/speech text verbatim
    # (voice-check-h); judgement delegates grant authority.
    from src.common.grant_value import _split_secret

    if _split_secret(text):
        return True
    # Invisible fillers / CGJ / tag chars / leading combining
    # mark split one visual text into shadow spellings
    # (voice-check-h); judgement delegates approval authority
    # (body road keeps emoji ZWJ/VS and multiline).
    from src.common.approval_value import _invisible

    stripped = text.strip()
    if stripped and unicodedata.category(stripped[0]).startswith("M"):
        return True
    return _invisible(text.replace("\r", ""), body=True)


def _bounded_number(value: Any, low: float, high: float):
    """Exact finite number in range; giant int never crashes.

    float(10**400) raised OverflowError out of similarities/
    cost/budget/turn judgement (voice-check-h): int range
    compares before any float conversion."""
    if type(low) not in (int, float) or type(high) not in (int, float) \
            or (type(low) is float and not math.isfinite(low)) \
            or (type(high) is float and not math.isfinite(high)):
        return None
    if type(value) is int:
        return float(value) + 0.0 if low <= value <= high else None
    if type(value) is float and math.isfinite(value) \
            and low <= value <= high:
        return value + 0.0
    return None


def _label_or_empty(value: Any, cap: int) -> str:
    """Single-line label, one identity (voice-check-f).

    Delegates usage_label sole authority: NFKC canonical
    (fullwidth was a second identity), homoglyph/reserved/
    secret refuse, inner newline/tab never ride (header
    label allowed ``zh\\nX-Evil:`` injection)."""
    if type(cap) is not int or cap <= 0:
        return ""
    from src.common.usage_value import usage_label_or_none

    # Enclosing/private-use/unassigned shadow suffixes refuse
    # in the usage-label authority itself (usage-check-f;
    # voice-check-g copy deleted).
    return usage_label_or_none(value, cap) or ""


_RESERVED_PRINCIPALS = frozenset(
    {"null", "none", "undefined", "n/a", "global_legacy"})


def _identity_label_or_empty(value: Any, cap: int) -> str:
    """Voice/engine/provider identity, one spelling
    (speech-check-e): namespace prefixes (agent:/human/),
    Windows aliases (CON) and path spellings (a/b, alice.,
    alice:ads) rode as second voices/engines beside the
    bare identity; reserved placeholders rode in synth
    fields and provider tables.  Judgement delegates
    approval/path sole authorities; café/Chinese/space
    names keep."""
    label = _label_or_empty(value, cap)
    if not label or label.casefold() in _RESERVED_PRINCIPALS \
            or _ENCODED_IDENTITY.search(label):
        # Percent-encoded spelling (alice%2fbob) was a second
        # voice/engine beside the bare identity (voice-check-h).
        return ""
    from src.common.approval_value import _reserved_identity
    from src.common.path_value import component_or_none

    if _reserved_identity(label) or component_or_none(label) is None:
        return ""
    return label


def principal_or_empty(value: Any) -> str:
    """有界真文本 principal；secret/bidi/巨型读空走未注册门。

    One identity (voice-check-f): fullwidth alice enrolled
    as a second principal, Cyrillic homoglyph and reserved
    placeholders (null/global_legacy/role:admin) rode."""
    text = _label_or_empty(value, 256)
    if not text or text.casefold() in _RESERVED_PRINCIPALS \
            or _ENCODED_IDENTITY.search(text):
        return ""
    # Namespace prefixes (agent:/bot:/space:/...) and Windows
    # alias/path spellings (CON/alice./alice:ads/a/b) enrolled
    # as second principals beside the bare identity
    # (voice-check-g; approval/budget redteam-h/m same rule).
    # Judgement delegates approval/path sole authorities;
    # café/Chinese/space/email names keep.
    from src.common.approval_value import _reserved_identity
    from src.common.path_value import component_or_none

    if _reserved_identity(text) or component_or_none(text) is None:
        return ""
    return text


def similarities_or_empty(value: Any) -> list:
    """标定相似度只认 exact list/tuple 的有限真数字（-1..1）。"""
    if type(value) not in (list, tuple):
        return []
    out = []
    for item in value[:10000]:
        number = _bounded_number(item, -1.0, 1.0)
        if number is not None:
            out.append(number)
    return out


def enroll_clips_or_raise(clips: Any) -> list:
    """注册 clips 形状：二元组列表、样本一维有限、文件名真文本。"""
    if type(clips) not in (list, tuple):
        raise ValueError("注册录音格式不对，请重新录 2-3 句再试。")
    if len(clips) > MAX_ENROLL_CLIPS:
        raise ValueError("注册录音太多了，录 2-3 句就够，请减少后重试。")
    out = []
    for clip in clips:
        if type(clip) not in (list, tuple) or len(clip) != 2:
            raise ValueError("注册录音格式不对，请重新录 2-3 句再试。")
        samples, filename = clip
        wav_samples_or_raise(samples)
        for item in samples:
            if type(item) not in (int, float) \
                    or not math.isfinite(float(item)):
                raise ValueError(
                    "有一句录音数据不对（不是正常声音），请重新录一段。")
        if filename is not None:
            recording_filename_or_default(filename)
        out.append((samples, filename))
    return out


def recording_bytes_or_raise(data: Any) -> bytes:
    """录音数据须真字节；字符串/容器人话拒绝不进解码器。"""
    if type(data) in (bytes, bytearray, memoryview) \
            and 0 < len(data) <= MAX_RECORDING_BYTES:
        return bytes(data)
    raise ValueError("这段录音读不出来（格式不对或文件坏了），请重新录一段。")


def recording_filename_or_default(value: Any) -> str:
    """录音文件名须真文本/路径；空读默认名，容器人话拒绝。"""
    if value is None or (type(value) is str and value == ""):
        return "recording.wav"
    # Exact str / exact Path only: evil PathLike __fspath__,
    # a class merely named PosixPath, evil __eq__ empty
    # identity, and secret/bidi/huge names never ride into
    # decoders/logs (voice-check-e).
    if type(value) is str:
        raw = value
    elif type(value) in (pathlib.PosixPath, pathlib.WindowsPath):
        raw = os.fspath(value)
    else:
        raw = ""
    # One component only (voice-check-g): ../x.wav, absolute
    # paths, CON.wav and x.wav:ads rode to decoders and the
    # cloud multipart filename, leaking local paths / naming
    # a second file under Windows.  Alias judgement delegates
    # path_value; real Chinese/space names keep spelling.
    from src.common.path_value import alias_component_or_none

    if type(raw) is str and raw and len(raw) <= 1024 \
            and not _bad_text(raw) \
            and alias_component_or_none(raw) is not None:
        return raw
    raise ValueError("录音文件名不对，请重新录一段再发。")


def speaker_index_or_none(value: Any) -> int | None:
    """说话人编号：真整数 0..上限；bool/float/容器/负数读未知。"""
    return int_in_range_or_none(value, 0, MAX_SPEAKER_INDEX)


def turn_bounds_or_raise(start: Any, end: Any) -> tuple:
    """轮次时间：有限真数字且 0 <= start < end。"""
    # Exact numeric (subtitle-check-b): evil float __float__
    # fabricated turn bounds past this judgement; giant int
    # crashed float() (voice-check-h).
    start_f = _bounded_number(start, 0, 10 ** 15)
    end_f = _bounded_number(end, 0, 10 ** 15)
    if start_f is None or end_f is None:
        raise ValueError("说话人轮次时间不对。")
    if not 0 <= start_f < end_f:
        raise ValueError("说话人轮次时间不对。")
    return start_f, end_f


def segment_shape_or_raise(seg: Any, *, allow_nonfinite: bool = False) -> None:
    """字幕/转写段形状：文本真文本、时间真数字、说话人真编号。

    空文本段由调用方先跳过（不验时间，旧口径）；本判定只在
    文本在位时调用。时间合法性（0 <= start < end）仍归 TS 核。
    """
    text = _safe_attr(seg, "text")
    # Secret/bidi/shadow segment text rode into subtitles
    # verbatim (voice-check-g); multiline road kept.  Cap
    # before the secret scan: unbounded segment text burned
    # the scan whole (voice-check-h, 500k chars hung).
    if type(text) is not str or len(text) > 20000 \
            or _bad_text(text) or any(
            unicodedata.category(c) in CONTROL_LINE_PARAGRAPH_SEPARATOR_CATEGORIES
            and c not in "\n\t\r" for c in text):
        raise ValueError("字幕段文本不对。")
    for field in ("start", "end"):
        value = _safe_attr(seg, field)
        # ci35: the subtitle path lets the TS core judge
        # nan/inf (ms_nan/ms_overflow -> OverflowError, the
        # pinned contract); this gate only refuses non-numeric
        # shapes there. Direct callers keep the strict finite
        # gate (voice-check-g).
        if type(value) not in (int, float) or (
                type(value) is int and abs(value) > 10 ** 15) or (
                allow_nonfinite is not True
                and _bounded_number(value, -10 ** 15, 10 ** 15)
                is None):
            raise ValueError("字幕段时间不对。")
    speaker = _safe_attr(seg, "speaker")
    if speaker is not None and speaker_index_or_none(speaker) is None:
        raise ValueError("字幕段说话人编号不对。")


def segments_container_or_raise(segments: Any) -> list:
    """段容器只认 list/tuple/None；裸串/dict 不逐字/逐键读。"""
    if segments is None:
        return []
    # Exact container (subtitle-check-b): evil list __iter__
    # fabricated segments / materialised unbounded before caps.
    if type(segments) in (list, tuple):
        return list(segments)
    raise ValueError("字幕段格式不对。")


def wake_text_or_empty(value: Any) -> str:
    """唤醒识别文本须有界真文本；secret/bidi/容器读空。

    NFKC one spelling (voice-check-f): fullwidth wake text
    never matched the wake word."""
    if type(value) is not str:
        return ""
    text = unicodedata.normalize("NFKC", value[:10000])[:10000]
    return "" if _bad_text(text) else text


def listening_flag(value: Any) -> bool:
    """常驻监听开关只认真 True；"false"/容器绝不假开监听。"""
    return judged_flag(value)


def source_label_or_default(value: Any) -> str:
    """唤醒事件来源须有界真文本；垃圾读 mic 不骑行进面板。"""
    label = _label_or_empty(value, 64)
    # Reserved placeholders rode as a real source
    # (voice-check-g).
    return label if label and label.casefold() \
        not in _RESERVED_PRINCIPALS else "mic"


def samples_or_none(value: Any) -> Any:
    """唤醒采样须一维真数字（委托 audio_value）；垃圾读 None。"""
    try:
        return wav_samples_or_raise(value)
    except (ValueError, TypeError):
        return None


def voice_path_or_none(value: Any):
    """语音文件路径须真路径；容器/数字读 None 不崩不回吐。"""
    if value is None or (type(value) is str and value == ""):
        return None
    if type(value) is not str and type(value) not in (
            pathlib.PosixPath, pathlib.WindowsPath):
        return None
    try:
        return audio_path_or_raise(value)
    except (ValueError, TypeError):
        return None


def bounded_text_or_empty(value: Any, cap: int = 256) -> str:
    """结果面文本须有界真文本；secret/bidi/垃圾读空。

    Multiline transcript road kept (voice-check-f): labels
    canonicalise via _label_or_empty, transcript text only
    truncates and refuses bidi/control/secret."""
    if type(value) is not str or type(cap) is not int or cap <= 0:
        return ""
    text = value[:cap + 1024].strip()[:cap]
    if not text or _bad_text(text) or any(
            unicodedata.category(c) in CONTROL_LINE_PARAGRAPH_SEPARATOR_CATEGORIES
            and c not in "\n\t\r" for c in text):
        return ""
    return text


def sample_rate_or_zero(value: Any) -> int:
    """结果采样率须真整数有界；垃圾读 0 不骑行。"""
    if type(value) is int and 0 < value <= 768_000:
        return value
    return 0


def cost_or_zero(value: Any) -> float:
    """预估成本须有限非负真数字；垃圾读 0.0。

    -0.0 second zero and 1e308 astronomical cost rode
    (voice-check-f); cap aligns voice_value spend."""
    number = _bounded_number(value, 0, 10 ** 15)
    return 0.0 if number is None else number


# --- gateway voice residual (voice-check-c 2026-12-27) ---
# HTTP 面结果/状态形状：容器 space 原 str() repr 进 membership
# 校验、篡改 pipeline/settings 崩 status 或 "false" 假 ready、
# 篡改转写/翻译结果容器骑行、合成头 CRLF/容器崩与 NaN 成本、
# 预算异常篡改字段原样回吐、字幕段容器文本崩、分离轮次
# unhashable speaker 崩、深状态非映射崩、轮次计时 bool/NaN
# 强转存入。判定委托 failure_value/voice_value，不另立副本。


def gateway_space_or_none(value: Any) -> str | None:
    """Space 归属：空/global 读未绑 ""，有界单 token 原样，
    容器/巨型/带空白读 None（调用方中性 404，不泄漏）。"""
    if value is None or (
            type(value) is str and value in ("", "global")):
        return ""
    space = failure_space_or_none(value)
    # speech-check-d: fullwidth global canonicalised to
    # "global" but was a second (bound) bucket, not unbound.
    if space is None:
        return None
    if space.casefold() == "global":
        # Case spellings (GLOBAL/Global) were a second
        # bound bucket beside unbound global
        # (speech-check-e).
        return ""
    # Namespace/alias/path spellings were second spend and
    # membership buckets beside the bare Space
    # (voice-check-g); delegate approval/path authorities.
    from src.common.approval_value import _reserved_identity
    from src.common.path_value import component_or_none

    if _bad_text(space) or _reserved_identity(space) \
            or _ENCODED_IDENTITY.search(space) \
            or component_or_none(space) is None:
        return None
    return space


def result_text_or_empty(value: Any) -> str:
    """转写/翻译正文须有界真文本（可多行）；secret/bidi 读空。"""
    text = failure_multiline_text_or_empty(value, 20000)
    return "" if not text or _bad_text(text) else text


def label_or_empty(value: Any) -> str:
    """语言/引擎/模型/档位标签须有界单行真文本；垃圾读空。"""
    return _label_or_empty(value, 256)


def header_label_or_unknown(value: Any) -> str:
    """响应头标签须有界单行（防 CRLF 注入）；垃圾读 unknown。"""
    label = _label_or_empty(value, 128)
    return label if label and label.casefold() \
        not in _RESERVED_PRINCIPALS else "unknown"


def chars_or_zero(value: Any) -> int:
    """字数须真整数有界；bool/容器/负数读 0。"""
    if type(value) is int and 0 <= value <= 10_000_000:
        return value
    return 0


def error_text_or_neutral(value: Any, neutral: str) -> str:
    """引擎人话错误只认有界单行真文本；巨型/多行读中性句。"""
    return _label_or_empty(value, 500) or neutral


def providers_or_empty(value: Any) -> dict:
    """provider 表只认 exact dict 且值有界真文本；篡改行丢弃。

    Shadow duplicate keys conflict-drop (voice-check-f):
    ``tts`` + fullwidth ``ｔｔｓ`` were two providers, and
    padded spellings overwrote by order.  Case spellings
    (``tts``/``TTS``) were likewise two providers
    (voice-check-h)."""
    if type(value) is not dict:
        return {}
    out, poisoned, seen = {}, set(), {}
    for key, item in list(value.items())[:512]:
        label = _label_or_empty(key, 64)
        provider = _identity_label_or_empty(item, 64)
        identity = label.casefold()
        if not label or not provider or identity in poisoned:
            continue
        if identity in seen:
            del out[seen.pop(identity)]
            poisoned.add(identity)
            continue
        seen[identity] = label
        out[label] = provider
    return out


def status_section_or_empty(value: Any, _depth: int = 0) -> dict:
    """状态分节只认 exact dict 的判定标量叶子；篡改行丢弃。

    Shadow duplicate keys conflict-drop, -0.0 normalised
    (voice-check-f): ready + fullwidth ready coexisted and
    padded spellings overwrote by order."""
    if type(value) is not dict or _depth > 6:
        return {}
    out, poisoned, seen = {}, set(), {}
    from src.common.auth_value import _sensitive_key as _auth_sensitive
    from src.common.memory_value import _sensitive_key

    for key, item in list(value.items())[:512]:
        label = _label_or_empty(key, 64)
        # Sensitive-named keys (api_key/password/token)
        # rode status sections verbatim when the value was
        # not secret-shaped (speech-check-e); csrf/jwt/
        # signature synonyms likewise (voice-check-h).
        # Strip judgement delegates memory/auth authorities;
        # "author" stays legitimate.
        identity = label.casefold()
        if not label or identity in poisoned \
                or _sensitive_key(label) or _auth_sensitive(label):
            continue
        cleaned_item, keep = None, True
        if type(item) is bool or item is None:
            cleaned_item = item
        elif type(item) is int and abs(item) <= 10**15:
            cleaned_item = item
        elif type(item) is float and math.isfinite(item) \
                and abs(item) <= 10 ** 15:
            cleaned_item = item + 0.0
        elif type(item) is str:
            cleaned_item = _label_or_empty(item, 256)
            keep = bool(cleaned_item)
        elif type(item) is dict:
            cleaned_item = status_section_or_empty(item, _depth + 1)
        elif type(item) in (list, tuple):
            cleaned = []
            for x in item[:512]:
                if type(x) is bool or x is None:
                    cleaned.append(x)
                elif type(x) is int and abs(x) <= 10**15:
                    cleaned.append(x)
                elif type(x) is float and math.isfinite(x) \
                        and abs(x) <= 10 ** 15:
                    cleaned.append(x + 0.0)
                elif type(x) is str and _label_or_empty(x, 256):
                    cleaned.append(_label_or_empty(x, 256))
                elif type(x) is dict:
                    cleaned.append(
                        status_section_or_empty(x, _depth + 1))
            cleaned_item = cleaned
        else:
            keep = False
        if not keep:
            continue
        # Case spellings (ready/Ready) were two status keys
        # (voice-check-h): conflict-drop like fullwidth.
        if identity in seen:
            del out[seen.pop(identity)]
            poisoned.add(identity)
            continue
        seen[identity] = label
        out[label] = cleaned_item
    return out


def interrupt_ms_or_default(value: Any, default: int) -> int:
    """打断阈值须真整数有界；篡改读默认不骑行。"""
    if type(value) is int and 0 <= value <= 60_000:
        return value
    return default


# --- engine entry residual (voice-check-d 2026-12-27) ---
# 合成/转写引擎入口：容器文本原 AttributeError/KeyError 崩、
# 容器音色 repr（含 secret）进报错、字符串语速 TypeError、
# 语速 repr 回吐、字符串录音直达引擎、容器文件名/语言崩。
# 入口先判定 fail-closed 中性报错，垃圾零触达引擎/云端。


def speech_text_or_raise(value: Any) -> str:
    """合成/切句文本须真文本有界；容器/数字人话拒绝不回吐。

    Bidi/control rode to engines (voice-check-f); multiline
    road kept."""
    if type(value) is str and len(value) <= 200_000 \
            and not _bad_text(value) and not any(
                unicodedata.category(c) in UNSAFE_TEXT_CATEGORIES
                and c not in "\n\t\r" for c in value):
        return value
    raise ValueError("要读的文字不对，请给我一段文字再试。")


def voice_name_input_or_raise(value: Any) -> str:
    """音色须真文本（空串走默认/可选判定）；容器不回吐。

    One identity (voice-check-f): fullwidth name was a
    second voice, newline/homoglyph rode."""
    if type(value) is str and value == "":
        return ""
    label = _identity_label_or_empty(value, 128)
    if label:
        return label
    raise ValueError("音色不对，请换一个音色再试。")


def speed_or_raise(value: Any) -> float:
    """语速委托 ratio_value 唯一权威；垃圾中性拒绝不回吐。"""
    from src.common.ratio_value import bounded_ratio

    speed = bounded_ratio(value, low=0.5, high=2.0)
    if speed is None:
        raise ValueError("语速只能是 0.5–2.0 倍。")
    return speed


def language_input_or_raise(value: Any) -> str:
    """转写语言须真文本/空；容器人话拒绝不进引擎。"""
    if value is None or (type(value) is str and value == ""):
        return "zh"
    # Tag form via locale_value sole authority (language-check
    # 2026-12-28): garbage/fullwidth rode verbatim to engine.
    from src.common.locale_value import language_tag_or_none

    tag = language_tag_or_none(value)
    if tag is not None:
        return tag
    raise ValueError("转写语言不对，请换一种语言再试。")


def timing_input_or_none(value: Any) -> float | None:
    """轮次计时输入委托 voice_value 唯一权威；bool/NaN 读无。"""
    if type(value) not in (int, float):
        return None
    from src.common.voice_value import timing_ms_or_none

    return timing_ms_or_none(value)


# --- speech synthesis residual (speech-check-b 2026-12-27) ---
# 云端合成预算/结果/台账：负预估原绕成本上限、容器/NaN 预估
# 崩判定、容器模型 AttributeError、预算异常垃圾 format 崩且
# 模型原样回吐、SynthResult 垃圾照收、台账控制符 Space 拖垮
# 状态、垃圾 now 崩状态/记账、云端非字节音频照记账照返回。
MAX_SYNTH_WAV_BYTES = 64 * 1024 * 1024


def budget_estimate_or_raise(value: Any) -> float:
    """预估成本须有限非负真数字；负数绝不抵已花绕上限。"""
    number = _bounded_number(value, 0, 10 ** 15)
    if number is None:
        raise ValueError("语音合成预估成本不对，本次未调用。")
    return number  # -0.0 second zero normalised (voice-check-f)


def moment_or_none(value: Any):
    """时刻须真 datetime；垃圾读 None（调用方用当前时刻）。"""
    from datetime import datetime

    return value if type(value) is datetime else None


def evaluations_or_empty(value: Any) -> dict:
    """预算判定视图只认 exact dict 的标量叶子；容器/secret 行丢弃。"""
    if type(value) is not dict:
        return {}
    out, poisoned, seen = {}, set(), {}
    for key, item in list(value.items())[:512]:
        label = _label_or_empty(key, 64)
        identity = label.casefold()
        if not label or type(item) is not dict \
                or identity in poisoned:
            continue
        clean, sub_poisoned, sub_seen = {}, set(), {}
        for sub_key, sub in list(item.items())[:512]:
            sub_label = _label_or_empty(sub_key, 64)
            sub_identity = sub_label.casefold()
            if not sub_label or sub_identity in sub_poisoned:
                continue
            if sub_identity in sub_seen:
                del clean[sub_seen.pop(sub_identity)]
                sub_poisoned.add(sub_identity)
                continue
            sub_seen[sub_identity] = sub_label
            if type(sub) is bool or sub is None:
                clean[sub_label] = sub
            elif type(sub) is int and abs(sub) <= 10**15:
                clean[sub_label] = sub
            elif type(sub) is float and math.isfinite(sub) \
                    and abs(sub) <= 10 ** 15:
                clean[sub_label] = sub + 0.0
            elif sub_label in ("source", "status", "window_kind",
                               "scope_type", "severity", "action"):
                text = _label_or_empty(sub, 64)
                if text:
                    clean[sub_label] = text
        if identity in seen:
            del out[seen.pop(identity)]
            poisoned.add(identity)
            continue
        seen[identity] = label
        out[label] = clean
    return out


def synth_wav_or_raise(value: Any) -> bytes:
    """合成音频须真字节非空有界；文本/容器不冒充 wav。"""
    if type(value) in (bytes, bytearray, memoryview) \
            and 0 < len(value) <= MAX_SYNTH_WAV_BYTES:
        return bytes(value)
    raise ValueError("语音合成返回的音频不对，本次未采用。")


def synth_fields_or_raise(wav_bytes: Any, sample_rate: Any,
                          voice: Any, engine: Any,
                          estimated_cost_usd: Any, chars: Any) -> tuple:
    """SynthResult 全字段判定，返回规范化六元组。"""
    rate = sample_rate_or_zero(sample_rate)
    voice_label = _identity_label_or_empty(voice, 256)
    engine_label = _identity_label_or_empty(engine, 256)
    if not rate or not voice_label or not engine_label:
        raise ValueError("语音合成结果不对，本次未采用。")
    if type(chars) is not int or not 0 <= chars <= 10_000_000:
        raise ValueError("语音合成结果不对，本次未采用。")
    return (synth_wav_or_raise(wav_bytes), rate, voice_label,
            engine_label, budget_estimate_or_raise(estimated_cost_usd),
            chars)


def voice_names_or_empty(value: Any) -> list:
    """模型文件声音名只认有界真文本列表；坏名丢弃不骑行。"""
    if type(value) not in (list, tuple):
        return []
    out, seen = [], set()
    for item in value[:512]:
        label = _identity_label_or_empty(item, 256)
        # Case spellings were second voices beside the bare
        # name (voice-check-h): first spelling wins.
        if label and label.casefold() not in seen:
            seen.add(label.casefold())
            out.append(label)
    return out


def result_field_or_none(result: Any, field: str) -> Any:
    """结果字段只读存储值（实例 __dict__/普通类属性）。

    property 描述符钩子原可爆炸回吐 secret 或造字段
    （speech-check-c）；描述符永不跑，缺失读 None。
    """
    if type(field) is not str or not field.isidentifier():
        return None
    store = getattr(result, "__dict__", None)
    if type(store) is dict and field in store:
        return store[field]
    for klass in type(result).__mro__:
        if field in vars(klass):
            value = vars(klass)[field]
            return None if hasattr(value, "__get__") else value
    return None


# --- speech synthesis residual (speech-check-d 2026-12-28) ---
# providers local judgement duplicated identity rules:
# fullwidth space was a second spend bucket (global shadow
# too), homoglyph/reserved/bidi/huge/evil space rode or
# crashed, provider kind/value shadow read local, settings
# shadow keys/values were ignored or rode, ledger shadow
# top/window/space keys undercounted spend (fullwidth day
# never matched today, shadow spaces overwrote), cloud
# base_url/model/key rode unjudged. Judgement here, identity
# delegates usage_label/gateway_space, spend delegates
# voice_value; providers keeps no second copy.


def space_id_or_raise(value: Any) -> str:
    """Space one identity; empty/global unbound, garbage raises."""
    # ci35: whitespace-only is empty (unbound), not garbage --
    # gateway_space_or_none reads it None for membership 404s,
    # but the budget ledger's old contract normalises it.
    if type(value) is str and not value.strip():
        return ""
    space = gateway_space_or_none(value)
    if space is None or space.casefold() in _RESERVED_PRINCIPALS:
        raise ValueError("space_id must be a string")
    return space


def provider_settings_or_empty(value: Any) -> dict:
    """Settings provider choices: canonical keys/values only.

    Shadow duplicate keys conflict-drop (exact + fullwidth
    disagreeing never picks by order); container values
    never stringify into a choice."""
    if type(value) is not dict:
        return {}
    out, poisoned = {}, set()
    for key, item in list(value.items())[:512]:
        # Uppercase key was ignored, silently reading the
        # local default beside the configured provider
        # (voice-check-h): one canonical spelling.
        label = _label_or_empty(key, 64).lower()
        if label not in ("stt_provider", "tts_provider") \
                or label in poisoned:
            continue
        choice = _label_or_empty(item, 64).lower()
        if choice not in ("local", "openai"):
            continue
        if label in out:
            if out[label] != choice:
                del out[label]
                poisoned.add(label)
            continue
        out[label] = choice
    return out


def _spend_window_or_empty(value: Any, kind: str) -> dict:
    if type(value) is not dict:
        return {}
    import calendar

    from src.common.voice_value import spend_usd_or_zero

    out = {}
    for key, item in list(value.items())[:10000]:
        if type(key) is not str:
            continue
        text = unicodedata.normalize("NFKC", key.strip())
        parts = text.split("-")
        if kind == "days" and len(parts) == 3 \
                and len(parts[0]) == 4 and len(parts[1]) == 2 \
                and len(parts[2]) == 2:
            year, month, day = parts
        elif kind == "months" and len(parts) == 2 \
                and len(parts[0]) == 4 and len(parts[1]) == 2:
            year, month, day = parts[0], parts[1], "01"
        else:
            continue
        if not all(part.isascii() and part.isdigit()
                   for part in (year, month, day)):
            continue
        year_i, month_i, day_i = int(year), int(month), int(day)
        if not 1 <= year_i <= 9999 or not 1 <= month_i <= 12 \
                or not 1 <= day_i <= calendar.monthrange(
                    year_i, month_i)[1]:
            continue
        canonical = text
        # Shadow duplicates sum: undercounting spend would
        # widen the cap (speech-check-d).
        out[canonical] = min(
            10 ** 15,
            out.get(canonical, 0.0) + spend_usd_or_zero(item)) + 0.0
    return out


def _merge_spend_window(target: dict, extra: dict) -> None:
    for key, item in extra.items():
        target[key] = min(10 ** 15, target.get(key, 0.0) + item) + 0.0


def spend_ledger_or_empty(value: Any) -> dict:
    """TTS spend ledger: canonical keys, shadow rows summed."""
    empty = {"days": {}, "months": {}, "spaces": {}}
    if type(value) is not dict:
        return empty
    out = {"days": {}, "months": {}, "spaces": {}}
    for key, item in list(value.items())[:512]:
        label = _label_or_empty(key, 64)
        if label in ("days", "months"):
            _merge_spend_window(
                out[label], _spend_window_or_empty(item, label))
        elif label == "spaces" and type(item) is dict:
            for raw_id, entry in list(item.items())[:10000]:
                space = gateway_space_or_none(raw_id)
                if not space or space.casefold() in _RESERVED_PRINCIPALS \
                        or type(entry) is not dict:
                    continue
                bucket = out["spaces"].setdefault(
                    space, {"days": {}, "months": {}})
                for sub_key, sub in list(entry.items())[:512]:
                    sub_label = _label_or_empty(sub_key, 64)
                    if sub_label in ("days", "months"):
                        _merge_spend_window(
                            bucket[sub_label],
                            _spend_window_or_empty(sub, sub_label))
    return out
