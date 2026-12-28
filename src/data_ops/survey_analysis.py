"""问卷分析薄切片（数据组候选入列 2026-12-23）。

审计结论（140cov-B B22）：Formbricks AGPL-3.0 /
LimeSurvey GPL-2.0+ 收集端=E 外部 POC、嵌入 H；
SurveyJS 核心 MIT=D 候选。分析归 Jarvis 数据层：本
模块对调用方已收集的答卷做选择题计数/占比、量表
均值/中位数/分布、文本题答题数与脱敏样本。个人信息
口径先行：文本样本邮箱/电话脱敏、小样本（<min_sample）
整题抑制不报分布、越界量表值不计入且明示 invalid。
不收集、不外发、不建第二问卷系统。

判定唯一权威是 TS 核心 ``survey.analysis``
（sidecar/src/survey-analysis-judgement.ts，双引擎
233 批 A）：Space 门、题目 id/type/options/量表门、
responses/min_sample 门、小样本抑制、选择题计数/
占比、量表有效性与均值/中位数/极值、文本答题数/
均长/样本选择全归 TS；本模块只按旧序探针并提取
typed facts（真值/成员/等值布尔、计数、选项身份
索引、量表精确数值、文本长度），Space 原文（信封
除外）、题目 id/type、选项文本、答卷内容与文本样本
不进 IPC、本地回填，邮箱/电话脱敏留 Python 探针。
信封为 strip 后真 Space，空白主张走 global_legacy
由 TS 裁定旧拒绝。核心不可用抛错 fail-closed，绝不
编造判定。怪癖保：校验 strip id/type 而分析按 raw
值键控/分支（带空格 type 落文本支）、文本 answered
可低于 min_sample 不抑制、重复选项折叠首现、量表
界可为 NaN/inf。收窄登记：int 子类 min_sample 的
撒谎富比较不 honoured（精确存储值裁定，探针仍按旧
序运行）、选项身份索引解析的 hash/等值探针次数可
多于旧版、mutate 第二次 float() 出 NaN 时中位数排序
按 TS 比较器而非 CPython Timsort 不一致比较序。
"""
from __future__ import annotations

import math
import re
from typing import Any

MAX_QUESTIONS = 100
MAX_RESPONSES = 10000
MAX_SAMPLES = 5
_TYPES = ("choice", "scale", "text")
# 有界正则防 ReDoS：本地部分/域名标签/电话长度全封顶（RFC 5321/1035/E.164
# 量级），长 \w 或数字空格串不再多项式回溯。
_EMAIL_RE = re.compile(
    r"[\w.+-]{1,64}@[\w-]{1,63}(?:\.[\w-]{1,63}){1,8}")
_PHONE_RE = re.compile(r"(?<!\d)(?:\+?\d[\d -]{6,20}\d)(?!\d)")
# 脱敏样本最终只展示前 200 字；先截断再跑正则，无界文本不进引擎。
_REDACT_MAX_CHARS = 4000


class SurveyError(ValueError):
    """问卷分析非法请求（fail-closed）。"""


def _redact(text: str) -> str:
    text = _EMAIL_RE.sub("[已脱敏]", text[:_REDACT_MAX_CHARS])
    text = _PHONE_RE.sub("[已脱敏]", text)
    # Secret tokens in a text answer rode the displayed
    # samples verbatim; only email/phone were redacted
    # (sample-check-b).  The redaction authority judges
    # secret shapes; its placeholders replace them.
    from src.common.redaction import contains_secret, redact_text

    if contains_secret(text):
        text = redact_text(text)
    return text


def _judge(envelope: str, params: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.survey_analysis_judgement import judge

    return judge("survey_analysis", envelope, params)


def _float_fact(value: float) -> dict[str, Any]:
    if math.isnan(value):
        return {"cls": "nan", "text": None}
    if math.isinf(value):
        return {"cls": "inf" if value > 0 else "-inf", "text": None}
    return {"cls": "finite", "text": repr(value)}


def analyze(*, space_id: str, questions: list[dict[str, Any]],
            responses: list[dict[str, Any]],
            min_sample: int = 3) -> dict[str, Any]:
    """分析答卷；min_sample 以下整题抑制（小样本防反推个人）。"""
    # Probes staged in legacy order, stopping where
    # the old gates would have raised; TS decides.
    space_text = str(space_id or "").strip()
    space_empty = not space_text
    facts: dict[str, Any] = {
        "space_nonempty": not space_empty,
        "questions_is_list": None,
        "questions_len": None,
        "questions": None,
        "responses_is_list": None,
        "responses_len": None,
        "min_sample_is_int": None,
        "min_sample_text": None,
        "responses_all_dict": None,
        "analysis": None,
    }
    qid_texts: list[Any] = []
    qtype_texts: list[Any] = []
    result_keys: list[Any] = []
    raw_types: list[Any] = []
    choice_uniques: list[Any] = []
    choice_second: dict[tuple[int, int], Any] = {}
    text_samples: list[Any] = []

    questions_ok = False
    if not space_empty:
        questions_is_list = isinstance(questions, list)
        facts["questions_is_list"] = questions_is_list
        if questions_is_list:
            questions_len = len(questions)
            facts["questions_len"] = questions_len
            if questions_len <= MAX_QUESTIONS:
                qfacts: list[dict[str, Any]] = []
                facts["questions"] = qfacts
                seen: set[str] = set()
                questions_ok = True
                for question in questions:
                    qfact: dict[str, Any] = {
                        "is_dict": None, "qid_nonempty": None,
                        "qid_seen": None, "qtype_in_types": None,
                        "eq_choice": None, "options_truthy": None,
                        "eq_scale": None, "scale_parse_error": None,
                        "check_low": None, "check_high": None,
                    }
                    qfacts.append(qfact)
                    is_dict = isinstance(question, dict)
                    qfact["is_dict"] = is_dict
                    if not is_dict:
                        questions_ok = False
                        break
                    qid_text = str(question.get("id") or "").strip()
                    qtype_text = str(
                        question.get("type") or "").strip()
                    qid_texts.append(qid_text)
                    qtype_texts.append(qtype_text)
                    qid_empty = not qid_text
                    qfact["qid_nonempty"] = not qid_empty
                    if qid_empty:
                        questions_ok = False
                        break
                    qid_seen = qid_text in seen
                    qfact["qid_seen"] = qid_seen
                    if qid_seen:
                        questions_ok = False
                        break
                    qtype_in = qtype_text in _TYPES
                    qfact["qtype_in_types"] = qtype_in
                    if not qtype_in:
                        questions_ok = False
                        break
                    seen.add(qid_text)
                    eq_choice = bool(qtype_text == "choice")
                    qfact["eq_choice"] = eq_choice
                    if eq_choice:
                        options_empty = not question.get("options")
                        qfact["options_truthy"] = not options_empty
                        if options_empty:
                            questions_ok = False
                            break
                    eq_scale = bool(qtype_text == "scale")
                    qfact["eq_scale"] = eq_scale
                    if eq_scale:
                        try:
                            low = float(question["min"])
                            high = float(question["max"])
                        except (KeyError, TypeError, ValueError):
                            qfact["scale_parse_error"] = True
                            questions_ok = False
                            break
                        qfact["scale_parse_error"] = False
                        qfact["check_low"] = _float_fact(low)
                        qfact["check_high"] = _float_fact(high)
                        if low >= high:
                            questions_ok = False
                            break
    if questions_ok:
        responses_is_list = isinstance(responses, list)
        facts["responses_is_list"] = responses_is_list
        if responses_is_list:
            responses_len = len(responses)
            facts["responses_len"] = responses_len
            if responses_len <= MAX_RESPONSES:
                min_is_int = isinstance(min_sample, int)
                facts["min_sample_is_int"] = min_is_int
                if min_is_int:
                    # Legacy comparison probe runs for order;
                    # the exact stored value decides (see
                    # registered narrowing in the docstring).
                    bool(min_sample < 1)
                    exact_min = int.as_integer_ratio(min_sample)[0]
                    facts["min_sample_text"] = str(exact_min)
                    if exact_min >= 1:
                        all_dict = True
                        for response in responses:
                            if not isinstance(response, dict):
                                all_dict = False
                                break
                        facts["responses_all_dict"] = all_dict
                        if all_dict:
                            # Legacy result dict probes
                            # len(responses) again before
                            # the per-question analysis.
                            len(responses)
                            facts["analysis"] = _stage_analysis(
                                questions, responses, exact_min,
                                min_sample, result_keys, raw_types,
                                choice_uniques, choice_second,
                                text_samples)
    from src.dual_engine.survey_analysis_judgement import GLOBAL_SPACE

    envelope = GLOBAL_SPACE if space_empty else space_text
    verdict = _judge(envelope, facts)
    action = verdict.get("action")
    if action == "refuse_space":
        raise SurveyError("必须带 space_id（Space 隔离，fail-closed）")
    if action == "refuse_questions":
        raise SurveyError("questions 须为列表且不超过上限")
    if action == "refuse_question_dict":
        raise SurveyError("questions 每题须为 dict")
    if action == "refuse_id_type":
        index = verdict["index"]
        # qtype text refilled from the staged local copy.
        raise SurveyError(
            f"题目 id/type 非法: {qid_texts[index]!r}/"
            f"{qtype_texts[index]!r}")
    if action == "refuse_options":
        raise SurveyError(
            f"选择题须带 options: {qid_texts[verdict['index']]}")
    if action == "refuse_scale_parse":
        raise SurveyError(
            f"量表题须带数值 min/max: {qid_texts[verdict['index']]}")
    if action == "refuse_scale_range":
        raise SurveyError(
            f"量表 min 须小于 max: {qid_texts[verdict['index']]}")
    if action == "refuse_responses":
        raise SurveyError("responses 须为列表且不超过上限")
    if action == "refuse_min_sample":
        raise SurveyError("min_sample 须为正整数")
    if action == "refuse_response_dict":
        raise SurveyError("responses 每份须为 dict")
    if action == "raise_key_error":
        raise KeyError(choice_second[(
            verdict["question_index"], verdict["answer_index"])])
    out_questions: dict[Any, Any] = {}
    for index, qverdict in enumerate(verdict["questions"]):
        raw_type = raw_types[index]
        kind = qverdict["kind"]
        if kind == "suppressed":
            value: dict[str, Any] = {
                "type": raw_type, "answered": qverdict["answered"],
                "suppressed": True}
        elif kind == "choice":
            unique = choice_uniques[index]
            value = {
                "type": raw_type, "answered": qverdict["answered"],
                "suppressed": False,
                "counts": {unique[j]: qverdict["counts"][j]
                           for j in range(len(unique))},
                "invalid": qverdict["invalid"],
                "percents": {unique[j]: float(qverdict["percents"][j])
                             for j in range(len(unique))},
            }
        elif kind == "scale_empty":
            value = {
                "type": raw_type, "answered": qverdict["answered"],
                "suppressed": False, "count": 0,
                "invalid": qverdict["invalid"]}
        elif kind == "scale":
            value = {
                "type": raw_type, "answered": qverdict["answered"],
                "suppressed": False, "count": qverdict["count"],
                "invalid": qverdict["invalid"],
                "mean": float(qverdict["mean"]),
                "median": float(qverdict["median"]),
                "min": float(qverdict["min"]),
                "max": float(qverdict["max"]),
            }
        else:
            value = {
                "type": raw_type, "answered": qverdict["answered"],
                "suppressed": False,
                "avg_chars": float(qverdict["avg_chars"]),
                "samples": text_samples[index][
                    :qverdict["sample_count"]],
            }
        out_questions[result_keys[index]] = value
    return {
        "space_id": space_text,
        "response_count": verdict["response_count"],
        "questions": out_questions,
    }


def _stage_analysis(questions, responses, exact_min, min_sample,
                    result_keys, raw_types, choice_uniques,
                    choice_second, text_samples):
    """Probe answers per question in legacy order.

    Only typed facts leave this function; raw ids/types,
    option text, second-str text and redacted samples
    stay in the caller's local refill lists.
    """
    analysis: list[dict[str, Any]] = []
    for qindex, question in enumerate(questions):
        result_keys.append(question["id"])
        raw_id = question["id"]
        raw_type = question["type"]
        raw_types.append(raw_type)
        choice_uniques.append(None)
        text_samples.append(None)
        answers = []
        for response in responses:
            if raw_id in response and \
                    response[raw_id] not in (None, ""):
                answers.append(response[raw_id])
        # Legacy suppression comparison probe; exact
        # value decides (registered narrowing).
        bool(len(answers) < min_sample)
        afact: dict[str, Any] = {
            "answered": len(answers), "eq_choice_raw": None,
            "eq_scale_raw": None, "choice": None,
            "scale": None, "text": None,
        }
        analysis.append(afact)
        if len(answers) < exact_min:
            continue
        eq_choice = bool(raw_type == "choice")
        afact["eq_choice_raw"] = eq_choice
        if eq_choice:
            options = [str(option)
                       for option in question["options"]]
            counts = dict.fromkeys(options, 0)
            unique = list(counts)
            choice_uniques[qindex] = unique
            index_of = {option: j for j, option in enumerate(unique)}
            indices: list[Any] = []
            key_error_at = None
            for aindex, answer in enumerate(answers):
                if str(answer) in counts:
                    second = str(answer)
                    choice_second[(qindex, aindex)] = second
                    if second in index_of:
                        indices.append(index_of[second])
                    else:
                        key_error_at = aindex
                        break
                else:
                    indices.append(None)
            afact["choice"] = {
                "unique_count": len(unique), "answers": indices,
                "key_error_at": key_error_at}
            if key_error_at is not None:
                break
            continue
        eq_scale = bool(raw_type == "scale")
        afact["eq_scale_raw"] = eq_scale
        if eq_scale:
            low = float(question["min"])
            high = float(question["max"])
            entries = []
            for answer in answers:
                if isinstance(answer, bool):
                    entries.append({
                        "kind": "bool", "low_le": None,
                        "le_high": None, "value": None})
                elif not isinstance(answer, (int, float)):
                    entries.append({
                        "kind": "other", "low_le": None,
                        "le_high": None, "value": None})
                else:
                    first = float(answer)
                    low_le = low <= first
                    le_high = first <= high if low_le else None
                    value = None
                    if low_le and le_high:
                        value = _float_fact(float(answer))
                    entries.append({
                        "kind": "int" if isinstance(answer, int)
                        else "float",
                        "low_le": low_le, "le_high": le_high,
                        "value": value})
            afact["scale"] = {
                "low": _float_fact(low), "high": _float_fact(high),
                "answers": entries}
            continue
        texts = [str(answer).strip() for answer in answers
                 if str(answer).strip()]
        text_samples[qindex] = [
            _redact(text)[:200] for text in texts[:MAX_SAMPLES]]
        afact["text"] = {"lengths": [len(text) for text in texts]}
    return analysis
