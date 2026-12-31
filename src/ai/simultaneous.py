"""句级同传编排一期（九能力审计 2026-12-21，组3裁定）。

复用既有链：STT 分段（faster-whisper 段界）-> 段译
（voice/translate 唯一权威，模型网关档）-> 逐句 TTS。本模块只做
编排判定：partial 只显示不播报，整句 final 提交才翻译播报，
回改不污染已播报；双行字幕带段界时间戳。流式 AlignAtt 策略
（SimulStreaming MIT）为二期 POC，不整包引入。翻译/TTS 均注入
callable，未注入诚实报错，绝不编译文、不假装出声。

判定唯一权威是 TS core
sidecar/src/simultaneous-judgement.ts（IPC
voice.simultaneous，dual-engine 304批A）：翻译引擎/目标语言
初始化门（旧序）、partial 只显示、提交门（空句、段界序）、
译文空门与播报判定、双行字幕行纳入、stats 计数/模式，旧序
不变。本模块只按旧序探针 typed facts 并本地回填原文，核心
不可用 fail-closed。
"""
from __future__ import annotations

from typing import Any, Callable, Dict, List, Optional


class SimultaneousError(ValueError):
    pass


def _judge(phase: str, params: dict) -> dict:
    from src.dual_engine import simultaneous_judgement as contract

    return contract.judge(
        "simultaneous",
        contract.envelope_space_id(),
        {"phase": phase, **params})


class SentenceInterpreter:
    def __init__(self, *, target_language: str,
                 translate: Callable, speak: Optional[Callable] = None):
        # Exact text/callables (subtitle-check-b): container
        # target str()-ified, non-callable engines crashed late.
        if type(target_language) is not str:
            raise SimultaneousError(
                "目标语言须是语言代码（如 zh-CN / en / ja）")
        if translate is not None and not callable(translate):
            raise SimultaneousError("无翻译引擎（voice/translate 未接）")
        if speak is not None and not callable(speak):
            raise SimultaneousError("播报引擎不可用")
        target = target_language.strip()
        verdict = _judge("init", {
            "translate_present": translate is not None,
            "target_len": len(target)})
        from src.common.subtitle_value import verdict_action

        if verdict_action(verdict) == "raise_no_translate":
            raise SimultaneousError("无翻译引擎（voice/translate 未接）")
        if verdict_action(verdict) == "raise_target":
            raise SimultaneousError("必须指定目标语言")
        # 目标语言标签走 locale_value 唯一判定（locale-sweep
        # 2026-12-26）：垃圾标签不进翻译链，合法标签规范化。
        # auto 只许作源语种（translate-sweep 2026-12-26）。
        from src.common.translate_value import translate_target_or_none

        normalized = translate_target_or_none(target)
        if normalized is None:
            raise SimultaneousError(
                "目标语言须是语言代码（如 zh-CN / en / ja）")
        self.target = normalized
        self._translate = translate
        self._speak = speak
        self.committed: List[Dict[str, Any]] = []
        self.partial: str = ""

    def feed_partial(self, text: str) -> Dict[str, Any]:
        """partial 只显示，永不翻译播报。"""
        from src.common.subtitle_value import plain_text_or_empty

        self.partial = plain_text_or_empty(text)
        verdict = _judge("partial", {})
        from src.common.subtitle_value import verdict_flag

        return {"display": self.partial,
                "committed": verdict_flag(verdict, "committed")}

    def commit_sentence(self, *, text: str, start: float,
                        end: float) -> Dict[str, Any]:
        from src.common.subtitle_value import plain_text_or_empty

        src = plain_text_or_empty(text)
        # 段界比较探针（旧序：空句先于段界，空句时不探针）：
        # 0 有序、1 end<start、2 不可比（旧 TypeError 回填）。
        bound_state = 0
        if src:
            try:
                bound_state = 1 if end < start else 0
            except TypeError:
                bound_state = 2
            if bound_state == 0:
                # NaN/Inf/negative/bool bounds pass end < start
                # (False for NaN); the speech authority refuses
                # them as illegal bounds (speech-sweep 2026-12-26).
                from src.common.speech_value import segment_bounds_or_none

                if segment_bounds_or_none(start, end) is None:
                    bound_state = 1
        verdict = _judge("commit_gate", {
            "src_len": len(src), "bound_state": bound_state})
        from src.common.subtitle_value import verdict_action

        action = verdict_action(verdict)
        if action == "raise_empty_sentence":
            raise SimultaneousError("空句不提交")
        if action == "raise_bounds":
            raise SimultaneousError("段界时间非法")
        if action == "raise_bound_type":
            # 本地回填旧 TypeError（原文与类型不变）。
            end < start  # noqa: B015
        if type(self.committed) is not list:
            raise SimultaneousError("字幕判定不可用。")
        from src.common.subtitle_value import MAX_SEGMENTS

        if len(self.committed) >= MAX_SEGMENTS:
            raise SimultaneousError("字幕段太多了。")
        result = self._translate(src, self.target)
        from src.common.subtitle_value import plain_text_or_empty

        # Exploding result attributes must not leak/ crash
        # (subtitle-check-b); unreadable reads empty.
        try:
            raw_translated = getattr(result, "text", result)
        except Exception:
            raw_translated = None
        translated = plain_text_or_empty(raw_translated)
        verdict = _judge("translated", {
            "translated_len": len(translated),
            "speak_present": self._speak is not None})
        from src.common.subtitle_value import (
            tier_or_default, verdict_action, verdict_flag)

        if verdict_action(verdict) == "raise_empty_translation" \
                or not translated:
            raise SimultaneousError("译文为空，不播报不入字幕")
        try:
            raw_tier = getattr(result, "tier", "injected")
        except Exception:
            raw_tier = None
        tier = tier_or_default(raw_tier)
        entry = {"source": src, "translated": translated,
                 "start": float(start), "end": float(end),
                 "tier": tier, "spoken": False}
        if self._speak is not None:
            self._speak(translated)
            entry["spoken"] = verdict_flag(verdict, "spoken")
        self.committed.append(entry)
        self.partial = ""
        return dict(entry)

    def dual_subtitles(self) -> List[Dict[str, Any]]:
        from src.common.subtitle_value import (
            dual_entry_or_raise, indices_or_raise)

        if type(self.committed) is not list:
            raise SimultaneousError("字幕判定不可用。")
        verdict = _judge("subtitles", {
            "committed_count": len(self.committed)})
        if type(verdict) is not dict:
            raise SimultaneousError("字幕判定不可用。")
        try:
            indices = indices_or_raise(
                verdict.get("indices"), len(self.committed))
            return [dual_entry_or_raise(self.committed[i])
                    for i in indices]
        except ValueError as exc:
            raise SimultaneousError(str(exc)) from exc

    def stats(self) -> Dict[str, Any]:
        # Tampered committed/verdict garbage crashed or rode
        # secret counts/mode out (subtitle-check-b): exact
        # shapes, counts must reconcile with committed rows.
        if type(self.committed) is not list:
            raise SimultaneousError("字幕判定不可用。")
        spoken_count = 0
        for entry in self.committed:
            if type(entry) is not dict \
                    or type(entry.get("spoken")) is not bool:
                raise SimultaneousError("字幕判定不可用。")
            spoken_count += 1 if entry["spoken"] else 0
        verdict = _judge("stats", {
            "committed_count": len(self.committed),
            "spoken_count": spoken_count})
        if type(verdict) is not dict:
            raise SimultaneousError("字幕判定不可用。")
        sentences = verdict.get("sentences")
        spoken = verdict.get("spoken")
        mode = verdict.get("mode")
        if type(sentences) is not int \
                or sentences != len(self.committed) \
                or type(spoken) is not int \
                or spoken != spoken_count \
                or mode != "sentence-level" \
                or type(mode) is not str:
            raise SimultaneousError("字幕判定不可用。")
        return {"sentences": sentences,
                "spoken": spoken,
                "target_language": self.target,
                "mode": mode}
