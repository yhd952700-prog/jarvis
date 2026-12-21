"""句级同传编排一期（九能力审计 2026-12-21，组3裁定）。

复用既有链：STT 分段（faster-whisper 段界）-> 段译
（voice/translate 唯一权威，模型网关档）-> 逐句 TTS。本模块只做
编排判定：partial 只显示不播报，整句 final 提交才翻译播报，
回改不污染已播报；双行字幕带段界时间戳。流式 AlignAtt 策略
（SimulStreaming MIT）为二期 POC，不整包引入。翻译/TTS 均注入
callable，未注入诚实报错，绝不编译文、不假装出声。
"""
from __future__ import annotations

from typing import Any, Callable, Dict, List, Optional


class SimultaneousError(ValueError):
    pass


class SentenceInterpreter:
    def __init__(self, *, target_language: str,
                 translate: Callable, speak: Optional[Callable] = None):
        if translate is None:
            raise SimultaneousError("无翻译引擎（voice/translate 未接）")
        self.target = str(target_language or "").strip()
        if not self.target:
            raise SimultaneousError("必须指定目标语言")
        self._translate = translate
        self._speak = speak
        self.committed: List[Dict[str, Any]] = []
        self.partial: str = ""

    def feed_partial(self, text: str) -> Dict[str, Any]:
        """partial 只显示，永不翻译播报。"""
        self.partial = str(text or "")
        return {"display": self.partial, "committed": False}

    def commit_sentence(self, *, text: str, start: float,
                        end: float) -> Dict[str, Any]:
        src = str(text or "").strip()
        if not src:
            raise SimultaneousError("空句不提交")
        if end < start:
            raise SimultaneousError("段界时间非法")
        result = self._translate(src, self.target)
        translated = str(getattr(result, "text", result) or "").strip()
        if not translated:
            raise SimultaneousError("译文为空，不播报不入字幕")
        tier = str(getattr(result, "tier", "injected"))
        entry = {"source": src, "translated": translated,
                 "start": float(start), "end": float(end),
                 "tier": tier, "spoken": False}
        if self._speak is not None:
            self._speak(translated)
            entry["spoken"] = True
        self.committed.append(entry)
        self.partial = ""
        return dict(entry)

    def dual_subtitles(self) -> List[Dict[str, Any]]:
        return [{"start": e["start"], "end": e["end"],
                 "source": e["source"], "translated": e["translated"]}
                for e in self.committed]

    def stats(self) -> Dict[str, Any]:
        return {"sentences": len(self.committed),
                "spoken": sum(1 for e in self.committed if e["spoken"]),
                "target_language": self.target,
                "mode": "sentence-level"}
