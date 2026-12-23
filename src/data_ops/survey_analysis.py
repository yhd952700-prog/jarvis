"""问卷分析薄切片（数据组候选入列 2026-12-23）。

审计结论（140cov-B B22）：Formbricks AGPL-3.0 /
LimeSurvey GPL-2.0+ 收集端=E 外部 POC、嵌入 H；
SurveyJS 核心 MIT=D 候选。分析归 Jarvis 数据层：本
模块对调用方已收集的答卷做选择题计数/占比、量表
均值/中位数/分布、文本题答题数与脱敏样本。个人信息
口径先行：文本样本邮箱/电话脱敏、小样本（<min_sample）
整题抑制不报分布、越界量表值不计入且明示 invalid。
不收集、不外发、不建第二问卷系统。
"""
from __future__ import annotations

import re
import statistics
from typing import Any

MAX_QUESTIONS = 100
MAX_RESPONSES = 10000
MAX_SAMPLES = 5
_TYPES = ("choice", "scale", "text")
_EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")
_PHONE_RE = re.compile(r"(?<!\d)(?:\+?\d[\d -]{6,}\d)(?!\d)")


class SurveyError(ValueError):
    """问卷分析非法请求（fail-closed）。"""


def _require_space(space_id: Any) -> str:
    space = str(space_id or "").strip()
    if not space:
        raise SurveyError("必须带 space_id（Space 隔离，fail-closed）")
    return space


def _redact(text: str) -> str:
    text = _EMAIL_RE.sub("[已脱敏]", text)
    return _PHONE_RE.sub("[已脱敏]", text)


def _check_questions(questions: Any) -> list[dict[str, Any]]:
    if not isinstance(questions, list) or len(questions) > MAX_QUESTIONS:
        raise SurveyError("questions 须为列表且不超过上限")
    seen: set[str] = set()
    for question in questions:
        if not isinstance(question, dict):
            raise SurveyError("questions 每题须为 dict")
        qid = str(question.get("id") or "").strip()
        qtype = str(question.get("type") or "").strip()
        if not qid or qid in seen or qtype not in _TYPES:
            raise SurveyError(f"题目 id/type 非法: {qid!r}/{qtype!r}")
        seen.add(qid)
        if qtype == "choice" and not question.get("options"):
            raise SurveyError(f"选择题须带 options: {qid}")
        if qtype == "scale":
            try:
                low, high = float(question["min"]), float(question["max"])
            except (KeyError, TypeError, ValueError) as exc:
                raise SurveyError(f"量表题须带数值 min/max: {qid}") from exc
            if low >= high:
                raise SurveyError(f"量表 min 须小于 max: {qid}")
    return questions


def _analyze_question(question: dict[str, Any],
                      responses: list[dict[str, Any]],
                      min_sample: int) -> dict[str, Any]:
    qid, qtype = question["id"], question["type"]
    answers = [r[qid] for r in responses
               if qid in r and r[qid] not in (None, "")]
    if len(answers) < min_sample:
        return {"type": qtype, "answered": len(answers),
                "suppressed": True}
    if qtype == "choice":
        options = [str(o) for o in question["options"]]
        counts = dict.fromkeys(options, 0)
        invalid = 0
        for answer in answers:
            if str(answer) in counts:
                counts[str(answer)] += 1
            else:
                invalid += 1
        valid = sum(counts.values())
        return {
            "type": qtype, "answered": len(answers),
            "suppressed": False, "counts": counts, "invalid": invalid,
            "percents": {option: (round(count / valid * 100, 1)
                                  if valid else 0.0)
                         for option, count in counts.items()},
        }
    if qtype == "scale":
        low, high = float(question["min"]), float(question["max"])
        values, invalid = [], 0
        for answer in answers:
            if (isinstance(answer, bool)
                    or not isinstance(answer, (int, float))
                    or not low <= float(answer) <= high):
                invalid += 1
            else:
                values.append(float(answer))
        if not values:
            return {"type": qtype, "answered": len(answers),
                    "suppressed": False, "count": 0, "invalid": invalid}
        return {
            "type": qtype, "answered": len(answers),
            "suppressed": False, "count": len(values),
            "invalid": invalid,
            "mean": round(sum(values) / len(values), 4),
            "median": statistics.median(values),
            "min": min(values), "max": max(values),
        }
    texts = [str(a).strip() for a in answers if str(a).strip()]
    return {
        "type": qtype, "answered": len(texts), "suppressed": False,
        "avg_chars": (round(sum(len(t) for t in texts) / len(texts), 1)
                      if texts else 0.0),
        "samples": [_redact(t)[:200] for t in texts[:MAX_SAMPLES]],
    }


def analyze(*, space_id: str, questions: list[dict[str, Any]],
            responses: list[dict[str, Any]],
            min_sample: int = 3) -> dict[str, Any]:
    """分析答卷；min_sample 以下整题抑制（小样本防反推个人）。"""
    space = _require_space(space_id)
    checked = _check_questions(questions)
    if not isinstance(responses, list) or len(responses) > MAX_RESPONSES:
        raise SurveyError("responses 须为列表且不超过上限")
    if not isinstance(min_sample, int) or min_sample < 1:
        raise SurveyError("min_sample 须为正整数")
    for response in responses:
        if not isinstance(response, dict):
            raise SurveyError("responses 每份须为 dict")
    return {
        "space_id": space, "response_count": len(responses),
        "questions": {q["id"]: _analyze_question(q, responses, min_sample)
                      for q in checked},
    }
