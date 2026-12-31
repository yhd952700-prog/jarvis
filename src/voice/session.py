"""语音会话状态机（大升级第二季 V1：语音真落地）。

U3 把识别 / 合成 / 唤醒做成了可插拔的服务层，但三段是散的：唤醒监听
（``wake.py``）检出唤醒词只记一笔事件，之后没有人接棒。本模块把整条
本地链路收成一个**会话状态机**，一轮对话在状态之间走完闭环：

    off ──start──▶ listening（常听，音频块持续过唤醒 spots）
    listening ──检出唤醒词──▶ awake（开窗收命令）
    awake ──说完（静音达标）/ 超时无声──▶ transcribing / 回 listening
    transcribing ──有文字──▶ thinking（命令交给处理器）
    thinking ──有回复──▶ speaking（逐句合成并送播放端）
    speaking ──播完──▶ listening（继续常听，等下一声唤醒）
    speaking ──用户插话（全双工打断）──▶ awake（插话即下一轮命令，免唤醒词）
    任一段失败 ──▶ 把人话提示交给提示端（能播就播报），回 listening

注入点（全部可换，演练与真机共用同一台状态机）：
* ``chunks``：音频块来源（float32 16k 单声道）。真机 = 麦克风采集
  （``wake._mic_chunks`` 同款迭代器）；演练 = 从 wav 文件切块注入。
* ``spot_fn``：唤醒检出（默认 ``wake.spot_samples``，真 sherpa KWS）。
* ``stt_provider`` / ``tts_provider``：默认走 U3 服务层
  （``providers.get_stt_provider()`` / ``get_tts_provider()``）。
* ``command_handler``：命令文字 → 回复文字（网关侧接聊天链路）。
* ``audio_out``：合成音频的去处（真机 = 控制台播放通道；演练 = 收集）。
* ``prompt_out``：人话提示的去处（默认尝试用 TTS 播报，失败只记录）。

延迟预算（毫秒，可用环境变量调，见 ``_budget_ms``）：每轮把实测耗时
与预算对表，超了记进轮次记录的 ``overruns``——只如实标记，不假装达标：
* ``capture``：唤醒命中 → 收命令结束的实测时长（只记数，不设预算——
  这段取决于人什么时候开口，不是机器的账）；
* ``transcribe``：说完 → 转写出文字，预算随音频时长放宽
  （基础 2000ms + 每秒音频 250ms，本地小模型 CPU 口径）；
* ``first_audio``：回复就绪 → 第一句合成出声，预算 3000ms；
* ``turn_total``：唤醒 → 播报结束，预算 30000ms（处理器含 LLM，只作参考线）。

失败人话口径（``human_voice_error``）：引擎没装、云端没配、没听清、
超时——全部翻成用户能直接照着做的话，原始异常只进日志不进用户面。
状态机本身不吞异常细节：轮次记录里 ``error`` 存人话，日志存原文。

进程内单例（``current_session``）：状态供 ``/v1/voice/status`` 与
聊天工具 ``voice_status`` 同口径展示；未来主题中央语音钮的状态联动
读的也是这份状态（经状态接口）。会话默认不开——常听要用户在设置里
打开常驻监听后，由网关侧按开关启停（见 ``sync_with_listening_setting``）。
"""

from __future__ import annotations

import logging
import os
import queue
import threading
import time
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, Iterable, List, Optional

from src.common.clock_value import monotonic_or_none, monotonic_reading
from src.common.engines import EngineUnavailableError
from src.common.rate_value import sample_rate_or_default
from src.common.session_value import session_id_or_none

logger = logging.getLogger("jarvis.voice.session")

_STREAM_END = object()  # 采集泵流结束标记（队列内哨兵）

#: 采集泵有界队列（与 wake 音频队列同口径 50 块）：思考/播报期间
#: 麦克风不停，无界队列会把整段音频攒进内存。满时丢最旧块——
#: 实时音频过期即无用，最新插话必须留得下。
_INBOX_MAXSIZE = 50


def _finite_seconds(value: Any) -> float:
    number = monotonic_or_none(value)
    return round(number, 1) if number is not None else 0.0


def _put_drop_oldest(inbox: "queue.Queue[Any]", item: Any) -> None:
    # queue-check d: judgement in queue_value sole authority —
    # tampered maxsize<=0 read unbounded, broken queue spun
    # forever, evil queue crashed the capture pump.
    from src.common.queue_value import drop_oldest_put

    drop_oldest_put(
        getattr(inbox, "put_nowait", None),
        getattr(inbox, "get_nowait", None),
        item, queue_obj=inbox, expected_maxsize=_INBOX_MAXSIZE)


#: 状态名（前端联动与状态接口共用这套词）。
STATE_OFF = "off"
STATE_LISTENING = "listening"
STATE_AWAKE = "awake"
STATE_TRANSCRIBING = "transcribing"
STATE_THINKING = "thinking"
STATE_SPEAKING = "speaking"

#: 静音/语音判定唯一权威在 src.voice.vad（sherpa Silero 真 VAD，
#: 模型未下载时如实回落 RMS）；此处仅 re-export 旧名供既有调用方。
from .vad import SILENCE_RMS, create_speech_detector, rms as _rms  # noqa: E402
__all__ = ["SILENCE_RMS", "_rms"]
#: 命令最长收多少秒（超了截断转写，不无限收）。
MAX_COMMAND_SECONDS = 30.0
#: 唤醒后等开口的窗口：窗口内全是静音就当误唤/没想好，回常听。
AWAKE_WINDOW_SECONDS = 6.0
#: 说完判定秒数不再写死：读语音设置 min_silence_duration_ms
#: （src.voice.settings，400/600/800/1200 四档，默认 800）。

_BUDGET_DEFAULTS = {
    "first_audio": 3000,
    "turn_total": 30000,
}


def _budget_ms(name: str) -> int:
    # Budget judgement is the voice authority: env digits
    # are bounded, a huge budget is no budget
    # (voice-sweep 2026-12-26).
    from src.common.voice_value import budget_ms_or_default

    raw = os.environ.get(f"JARVIS_VOICE_BUDGET_{name.upper()}_MS")
    return budget_ms_or_default(raw, _BUDGET_DEFAULTS[name])


def transcribe_budget_ms(audio_seconds: float) -> int:
    """转写预算：基础 2000ms + 每秒音频 250ms（环境变量可整体覆盖）。"""
    from src.common.voice_value import transcribe_budget_ms_value

    return transcribe_budget_ms_value(
        audio_seconds,
        os.environ.get("JARVIS_VOICE_BUDGET_TRANSCRIBE_MS"))


# --------------------------------------------------------------------------- #
# 失败人话
# --------------------------------------------------------------------------- #

PROMPT_NOT_HEARD = "没听清，请再说一遍。"
PROMPT_NO_COMMAND = "我在呢，您说。"
PROMPT_TIMEOUT = "这次处理有点久，请再说一遍。"
PROMPT_STT_DOWN = "语音识别还没装好，暂时听不了话。"
PROMPT_TTS_DOWN = "语音播报还没装好，这次先看文字吧。"
PROMPT_GENERIC = "语音这边出了点问题，请再试一次。"


def human_voice_error(exc: BaseException, stage: str = "") -> str:
    """把语音链路的异常翻成人话：用户看得懂、知道下一步做什么。

    stage = 'stt' | 'tts' | 'wake' | ''（决定落在哪句兜底上）。
    引擎未装类（EngineUnavailableError）直接用它自带的人话 + 安装提示。
    """
    if isinstance(exc, EngineUnavailableError):
        hint = f" {exc.install_hint}" if exc.install_hint else ""
        return f"{exc.detail}{hint}".strip()
    if isinstance(exc, TimeoutError):
        return PROMPT_TIMEOUT
    text = str(exc) or ""
    if "没有返回文字" in text or "全是静音" in text:
        return PROMPT_NOT_HEARD
    if stage == "stt":
        return "语音识别失败了，请再说一遍；反复失败就先用打字。"
    if stage == "tts":
        return PROMPT_TTS_DOWN
    if stage == "wake":
        return "唤醒词引擎还没准备好，请先在设置里把唤醒模型下载好。"
    return PROMPT_GENERIC


# --------------------------------------------------------------------------- #
# 音频小工具（标准库 + numpy，与 stt.py 的备用解码同口径）
# --------------------------------------------------------------------------- #


def samples_to_wav_bytes(samples: Any, sample_rate: int = 16000) -> bytes:
    """float32 单声道样本 → 16-bit PCM wav 字节（喂给 STT provider）。

    唯一实现在 ``src.voice.wav_codec``（与 tts 共用）。
    """
    from .wav_codec import samples_to_wav_bytes as _impl

    return _impl(samples, sample_rate)


def wav_bytes_to_chunks(data: bytes, chunk_seconds: float = 0.1) -> List[Any]:
    """录音字节 -> 16k float32 样本块列表（演练注入用）。

    解码走唯一权威 ``src.voice.audio_decode``（PyAV）；旧手写版只认
    16 位 PCM wav + 线性插值重采样，已删。
    """
    from .audio_decode import decode_to_16k_mono

    pcm = decode_to_16k_mono(data)
    from src.common.speech_value import chunk_seconds_or_default

    step = max(1, int(16000 * chunk_seconds_or_default(chunk_seconds)))
    return [pcm[i: i + step] for i in range(0, len(pcm), step)]


# --------------------------------------------------------------------------- #
# 状态机
# --------------------------------------------------------------------------- #


@dataclass
class TurnRecord:
    """一轮语音对话的实测记录（状态轨迹 + 各段耗时 + 预算对表）。"""

    started_at: float = 0.0
    states: List[str] = field(default_factory=list)
    transcript: str = ""
    reply_chars: int = 0
    timings_ms: Dict[str, Optional[float]] = field(
        default_factory=lambda: {
            "capture": None,
            "transcribe": None,
            "think": None,
            "first_audio": None,
            "turn_total": None,
        }
    )
    overruns: List[str] = field(default_factory=list)
    interrupted: bool = False  # 播报被用户插话打断（全双工 barge-in）
    interrupt_reason: str = ""
    prompt: str = ""  # 本轮给用户的人话提示（没听清/失败时才有）
    error: str = ""  # 人话版错误（原始异常只进日志）


class VoiceSession:
    """一台语音会话状态机。线程安全的状态读写；run_stream 阻塞式跑流。"""

    def __init__(
        self,
        *,
        spot_fn: Optional[Callable[[Any, int], bool]] = None,
        stt_provider: Any = None,
        tts_provider: Any = None,
        command_handler: Optional[Callable[[str], str]] = None,
        audio_out: Optional[Callable[[bytes], None]] = None,
        prompt_out: Optional[Callable[[str], None]] = None,
        sample_rate: int = 16000,
        clock: Callable[[], float] = time.monotonic,
        agent_id: str = "jarvis",
        vad_detector: Any = None,
        settings_fn: Optional[Callable[[], Dict[str, Any]]] = None,
    ) -> None:
        # 11 状态归属：语音默认是 Jarvis 本体聆听；员工语音会话
        # 由构造方绑 bot_id，状态只更新对应员工。垃圾 agent_id
        # 拒绝构造，绝不 str() 化成 repr、也不静默落回本体
        # 冒充 Jarvis 聆听（session-check-b）。
        judged_agent = session_id_or_none(agent_id)
        if judged_agent is None:
            raise ValueError("agent_id 无效")
        self.agent_id = judged_agent
        self._spot_fn = spot_fn
        self._stt = stt_provider
        self._tts = tts_provider
        self._handler = command_handler
        self._audio_out = audio_out or (lambda _b: None)
        self._prompt_out = prompt_out
        # Bad rates land on 16000: 0 divided by zero in every
        # seconds computation, negative made durations negative
        # (rate-sweep 2026-12-26).
        self._sample_rate = sample_rate_or_default(sample_rate)
        self._clock = clock
        self._lock = threading.Lock()
        self._state = STATE_OFF
        self._state_since = monotonic_reading(clock)
        self._last_turn: Optional[TurnRecord] = None
        self._last_prompt = ""
        self._turns_done = 0
        self._running = False
        # 全双工：VAD 判定（真 sherpa Silero 或如实标注的 RMS 回落）
        # 与语音调参（静音/插话/冷却，设置面唯一权威）均可注入演练。
        self._vad = vad_detector
        self._settings_fn = settings_fn

    # -- 状态读写 -------------------------------------------------------- #

    def _set_state(self, state: str, turn: Optional[TurnRecord] = None) -> None:
        with self._lock:
            previous = self._state
            self._state = state
            self._state_since = monotonic_reading(self._clock)
            if turn is not None and (not turn.states or turn.states[-1] != state):
                turn.states.append(state)
        # 真实聆听开始/结束 -> 11 状态（同状态重复设置不重发）。
        if state != previous and state in (STATE_LISTENING, STATE_OFF):
            try:
                from ..avatar_state_adapters import (
                    notify_listening_ended,
                    notify_listening_started,
                )

                if state == STATE_LISTENING:
                    notify_listening_started(self.agent_id)
                else:
                    notify_listening_ended(self.agent_id)
            except Exception:  # noqa: BLE001 - 状态面不拖垮语音会话
                pass

    @property
    def state(self) -> str:
        with self._lock:
            return self._state

    def status(self) -> Dict[str, Any]:
        with self._lock:
            last = self._last_turn
            return {
                "state": self._state,
                "state_seconds": _finite_seconds(
                    monotonic_reading(self._clock) - self._state_since),
                "running": self._running,
                "turns_done": self._turns_done,
                "last_prompt": self._last_prompt,
                "last_turn": None
                if last is None
                else {
                    "transcript": last.transcript,
                    "reply_chars": last.reply_chars,
                    "states": list(last.states),
                    "timings_ms": dict(last.timings_ms),
                    "overruns": list(last.overruns),
                    "interrupted": last.interrupted,
                    "interrupt_reason": last.interrupt_reason,
                    "prompt": last.prompt,
                    "error": last.error,
                },
                "duplex": self._duplex_status(),
                "budgets_ms": {
                    "first_audio": _budget_ms("first_audio"),
                    "turn_total": _budget_ms("turn_total"),
                    "transcribe_base": 2000,
                    "transcribe_per_audio_second": 250,
                },
            }

    # -- 依赖（懒加载默认值，演练时全注入） ------------------------------- #

    def _spot(self, samples: Any) -> bool:
        if self._spot_fn is not None:
            return bool(self._spot_fn(samples, self._sample_rate))
        from .wake import spot_samples

        return bool(spot_samples(samples, self._sample_rate))

    def _stt_provider(self) -> Any:
        if self._stt is None:
            from .providers import get_stt_provider

            self._stt = get_stt_provider()
        return self._stt

    def _tts_provider(self) -> Any:
        if self._tts is None:
            from .providers import get_tts_provider

            self._tts = get_tts_provider()
        return self._tts

    def _settings(self) -> Dict[str, Any]:
        if self._settings_fn is not None:
            settings = self._settings_fn()
        else:
            from .settings import load_voice_settings

            settings = load_voice_settings()
        # A non-dict settings shape must not crash status().
        return settings if isinstance(settings, dict) else {}

    def _detector(self) -> Any:
        if self._vad is None:
            self._vad = create_speech_detector(self._sample_rate)
        return self._vad

    def _duplex_status(self) -> Dict[str, Any]:
        from .vad import vad_status

        settings = self._settings()
        return {
            "barge_in": True,
            "vad": vad_status(),
            "interrupt_min_ms": settings.get("interrupt_min_ms"),
            "interrupt_cooldown_ms": settings.get("interrupt_cooldown_ms"),
            "min_silence_duration_ms": settings.get("min_silence_duration_ms"),
            # 无回声消除（AEC）：外放时靠冷却+持续插话阈值防自触发，
            # 如实标注，不冒充全双工已含 AEC。
            "echo_cancellation": False,
        }

    def _emit_prompt(self, text: str, turn: TurnRecord) -> None:
        """人话提示出口：优先外部注入，其次尝试 TTS 播报，最后只记录。"""
        turn.prompt = text
        with self._lock:
            self._last_prompt = text
        if self._prompt_out is not None:
            try:
                self._prompt_out(text)
                return
            except Exception:  # noqa: BLE001 - 提示出口坏了不许拖垮状态机
                logger.warning("语音提示出口失败", exc_info=True)
                return
        try:
            result = self._tts_provider().synthesize(text)
            self._audio_out(result.wav_bytes)
        except Exception:  # noqa: BLE001 - 播不出来就只记录（状态里能看到）
            logger.info("人话提示未能播报（TTS 不可用）：%s", text)

    # -- 主循环 ------------------------------------------------------------ #

    def run_stream(self, chunks: Iterable[Any]) -> None:
        """阻塞式跑完一条音频块流：常听 → 唤醒 → 收命令 → 转写 → 处理
        → 播报 → 回常听，直到流结束或 stop() 被调用。

        全双工：采集泵线程持续把块入队，播报/思考期间麦克风不停——
        播报中用户持续插话达 interrupt_min_ms 即打断剩余播报，插话
        音频直接成为下一轮命令（免唤醒词）。旧半双工同步消费已删。
        """
        with self._lock:
            self._running = True
        self._set_state(STATE_LISTENING)
        inbox: "queue.Queue[Any]" = queue.Queue(maxsize=_INBOX_MAXSIZE)
        end = _STREAM_END

        def _pump() -> None:
            try:
                for chunk in chunks:
                    if not self._running:
                        break
                    _put_drop_oldest(inbox, chunk)
            except Exception:  # noqa: BLE001 - 采集源断了按流结束处理
                logger.warning("语音采集源中断", exc_info=True)
            finally:
                _put_drop_oldest(inbox, end)

        pump = threading.Thread(target=_pump, name="voice-pump", daemon=True)
        pump.start()

        ended = {"flag": False}

        def next_chunk() -> Any:
            if ended["flag"]:
                return None
            item = inbox.get()
            if item is end:
                ended["flag"] = True
                return None
            return item

        try:
            seed: Optional[List[Any]] = None
            while self._running:
                if seed is None:
                    chunk = next_chunk()
                    if chunk is None:
                        break
                    if len(chunk) == 0 or not self._spot(chunk):
                        continue
                seed = self._run_one_turn(next_chunk, inbox, seed=seed)
                if not self._running or (seed is None and ended["flag"]):
                    break
                if seed is None:
                    self._set_state(STATE_LISTENING)
        finally:
            with self._lock:
                self._running = False
            self._set_state(STATE_OFF)

    def stop(self) -> None:
        with self._lock:
            self._running = False

    def _poll_barge_in(
        self, inbox: "queue.Queue[Any]", speaking_since: float
    ) -> Optional[List[Any]]:
        """播报间隙非阻塞排空队列查插话；达阈值返回插话音频种子。

        冷却期内不查（防外放回声自触发；无 AEC 如实标注在状态面）。
        未达持续阈值的零星声响丢弃（咳嗽/碰麦不算插话）。
        """
        settings = self._settings()
        from src.common.speech_value import setting_seconds_or_default

        cooldown = setting_seconds_or_default(
            settings.get("interrupt_cooldown_ms"),
            default_ms=0, low_ms=0, high_ms=2000)
        if monotonic_reading(self._clock) - speaking_since < cooldown:
            return None
        need = setting_seconds_or_default(
            settings.get("interrupt_min_ms"),
            default_ms=300, low_ms=100, high_ms=1000)
        detector = self._detector()
        captured: List[Any] = []
        speech_run = 0.0
        while True:
            try:
                chunk = inbox.get_nowait()
            except queue.Empty:
                break
            if chunk is _STREAM_END:
                inbox.put(chunk)  # 流结束标记不许被打断判定吞掉
                break
            if chunk is None or len(chunk) == 0:
                continue
            seconds = len(chunk) / self._sample_rate
            if detector.is_speech(chunk):
                speech_run += seconds
                captured.append(chunk)
                if speech_run >= need:
                    return captured
            elif captured:
                captured.append(chunk)  # 插话中的短停顿保留进种子
                if speech_run and seconds > 0.3:
                    captured, speech_run = [], 0.0
        return None

    def _run_one_turn(
        self,
        next_chunk: Callable[[], Any],
        inbox: "queue.Queue[Any]",
        seed: Optional[List[Any]] = None,
    ) -> Optional[List[Any]]:
        """跑一轮；被插话打断时返回插话种子（下一轮免唤醒），否则 None。"""
        import numpy as np

        turn = TurnRecord(started_at=monotonic_reading(self._clock))
        wake_at = monotonic_reading(self._clock)
        self._set_state(STATE_AWAKE, turn)
        settings = self._settings()
        from src.common.speech_value import setting_seconds_or_default

        end_silence = setting_seconds_or_default(
            settings.get("min_silence_duration_ms"),
            default_ms=800, low_ms=400, high_ms=1200)
        detector = self._detector()
        detector.reset()

        # 收命令：窗口内等开口，开口后收到说完为止（或最长时长截断）。
        # seed = 打断播报的插话音频，已是开口状态，直接续收。
        captured: List[Any] = list(seed or [])
        heard_speech = bool(captured)
        silence_run = 0.0
        waited = 0.0
        captured_seconds = sum(len(c) for c in captured) / self._sample_rate
        while True:
            if not self._running:
                break
            chunk = next_chunk()
            if chunk is None:
                break
            if len(chunk) == 0:
                continue
            chunk_seconds = len(chunk) / self._sample_rate
            loud = detector.is_speech(chunk)
            if not heard_speech:
                waited += chunk_seconds
                if loud:
                    heard_speech = True
                    captured.append(chunk)
                    captured_seconds += chunk_seconds
                elif waited >= AWAKE_WINDOW_SECONDS:
                    break  # 唤醒后没人说话：当误唤，安静回常听
                continue
            captured.append(chunk)
            captured_seconds += chunk_seconds
            if loud:
                silence_run = 0.0
            else:
                silence_run += chunk_seconds
                if silence_run >= end_silence:
                    break
            if captured_seconds >= MAX_COMMAND_SECONDS:
                break

        capture_done = monotonic_reading(self._clock)
        turn.timings_ms["capture"] = round((capture_done - wake_at) * 1000, 1)
        if not heard_speech or not captured:
            with self._lock:
                self._last_turn = turn
            return None

        audio = np.concatenate(captured) if len(captured) > 1 else captured[0]
        audio_seconds = len(audio) / self._sample_rate

        # 转写。
        self._set_state(STATE_TRANSCRIBING, turn)
        t0 = monotonic_reading(self._clock)
        try:
            result = self._stt_provider().transcribe(
                samples_to_wav_bytes(audio, self._sample_rate),
                "command.wav",
                "zh",
            )
            text = (result.text or "").strip()
        except Exception as exc:  # noqa: BLE001 - 翻成人话提示，不炸会话
            logger.warning("语音转写失败：%s", exc)
            turn.error = human_voice_error(exc, stage="stt")
            turn.timings_ms["transcribe"] = round((monotonic_reading(self._clock) - t0) * 1000, 1)
            self._finish_turn(turn)
            self._emit_prompt(turn.error, turn)
            return None
        turn.timings_ms["transcribe"] = round((monotonic_reading(self._clock) - t0) * 1000, 1)
        if turn.timings_ms["transcribe"] > transcribe_budget_ms(audio_seconds):
            turn.overruns.append("transcribe")
        turn.transcript = text
        if not text:
            self._finish_turn(turn)
            self._emit_prompt(PROMPT_NOT_HEARD, turn)
            return None

        # 处理（命令 → 回复）。思考期间采集泵不停，插话块在队列里
        # 等播报开始即被打断判定消费，不丢失。
        self._set_state(STATE_THINKING, turn)
        t0 = monotonic_reading(self._clock)
        try:
            reply = ""
            if self._handler is not None:
                reply = (self._handler(text) or "").strip()
        except Exception as exc:  # noqa: BLE001
            logger.warning("语音命令处理失败：%s", exc)
            turn.error = human_voice_error(exc)
            turn.timings_ms["think"] = round((monotonic_reading(self._clock) - t0) * 1000, 1)
            self._finish_turn(turn)
            self._emit_prompt(PROMPT_GENERIC, turn)
            return None
        turn.timings_ms["think"] = round((monotonic_reading(self._clock) - t0) * 1000, 1)
        turn.reply_chars = len(reply)
        if not reply:
            self._finish_turn(turn)
            return None

        # 播报：逐句合成；每句前查插话（全双工打断），第一句出声
        # 即记 first_audio。
        self._set_state(STATE_SPEAKING, turn)
        from .tts import split_sentences

        t0 = monotonic_reading(self._clock)
        first = True
        try:
            for sentence in split_sentences(reply):
                if not self._running:
                    break
                barge = self._poll_barge_in(inbox, t0)
                if barge:
                    turn.interrupted = True
                    turn.interrupt_reason = "barge_in"
                    self._finish_turn(turn)
                    return barge
                synth = self._tts_provider().synthesize(sentence)
                if first:
                    turn.timings_ms["first_audio"] = round(
                        (monotonic_reading(self._clock) - t0) * 1000, 1
                    )
                    if turn.timings_ms["first_audio"] > _budget_ms("first_audio"):
                        turn.overruns.append("first_audio")
                    first = False
                self._audio_out(synth.wav_bytes)
        except Exception as exc:  # noqa: BLE001
            logger.warning("语音播报失败：%s", exc)
            turn.error = human_voice_error(exc, stage="tts")
            self._finish_turn(turn)
            self._emit_prompt(PROMPT_TTS_DOWN, turn)
            return None
        self._finish_turn(turn)
        return None

    def _finish_turn(self, turn: TurnRecord) -> None:
        turn.timings_ms["turn_total"] = round((monotonic_reading(self._clock) - turn.started_at) * 1000, 1)
        if turn.timings_ms["turn_total"] > _budget_ms("turn_total"):
            turn.overruns.append("turn_total")
        with self._lock:
            self._last_turn = turn
            self._turns_done += 1


# --------------------------------------------------------------------------- #
# 进程内单例 + 与常驻监听开关的衔接
# --------------------------------------------------------------------------- #

_SESSION: Optional[VoiceSession] = None
_SESSION_LOCK = threading.Lock()
_SESSION_THREAD: Optional[threading.Thread] = None


def current_session() -> VoiceSession:
    global _SESSION
    with _SESSION_LOCK:
        if _SESSION is None:
            _SESSION = VoiceSession()
        return _SESSION


def session_status() -> Dict[str, Any]:
    """会话状态（状态接口/聊天工具共用；从未启动时如实报 off）。"""
    return current_session().status()


def start_session_background(
    chunks: Optional[Iterable[Any]] = None,
    *,
    command_handler: Optional[Callable[[str], str]] = None,
) -> Dict[str, Any]:
    """后台起一台会话状态机。chunks 为空 = 真麦克风采集（wake 同款）。

    麦克风起不来（没组件/没设备）时不假装在听：返回人话错误。
    """
    global _SESSION_THREAD
    session = current_session()
    if command_handler is not None:
        session._handler = command_handler  # noqa: SLF001 - 同模块装配点
    with _SESSION_LOCK:
        if _SESSION_THREAD is not None and _SESSION_THREAD.is_alive():
            return {"started": False, "reason": "already_running", **session.status()}
    if chunks is None:
        from .wake import _LISTENER_STOP, _mic_chunks

        chunks = _mic_chunks(_LISTENER_STOP)

        def _guarded() -> Iterable[Any]:
            try:
                yield from chunks
            except EngineUnavailableError as exc:
                session._emit_prompt(  # noqa: SLF001
                    human_voice_error(exc, stage="wake"), TurnRecord()
                )
                raise

        chunks = _guarded()
    thread = threading.Thread(
        target=session.run_stream, args=(chunks,), name="voice-session", daemon=True
    )
    with _SESSION_LOCK:
        _SESSION_THREAD = thread
    thread.start()
    return {"started": True, **session.status()}


def stop_session() -> Dict[str, Any]:
    session = current_session()
    session.stop()
    return session.status()
