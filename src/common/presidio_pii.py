"""Presidio 整套官方用法单出口（逐面换开源 Presidio 面）。

上游：microsoft/presidio，MIT。analyzer + anonymizer 整套：
AnalyzerEngine（预置 recognizer 全集）+ 官方 PatternRecognizer
配置中文实体（手机号/身份证/护照/标注姓名/标注地址），
AnonymizerEngine replace 算子统一 [REDACTED]。

NLP 引擎：官方 SpacyNlpEngine + en_core_web_sm（NER 人名/地名）。
模型未装时 status 如实 not_ready，绝不假绿；调用方回落
src.common.redaction 唯一权威（密钥/厂商令牌面 Presidio 不覆盖，
仍归 redaction，不双写）。
"""
from __future__ import annotations

import threading
from typing import Any, Dict, List, Tuple

_LOCK = threading.Lock()
_ENGINES: Tuple[Any, Any] | None = None
_LOAD_ERROR = ""

# 官方 PatternRecognizer 配置（实体定义是配置，不是自研引擎）：
# (entity, pattern_name, regex, score, context)
_CN_PATTERNS = (
    ("CN_MOBILE", "cn_mobile",
     r"(?<!\d)(?:(?:\+|00)?86[- ._/]?)?1[3-9]\d[- ._/]?\d{4}[- ._/]?\d{4}(?!\d)",
     0.9, ["手机", "电话", "phone", "mobile"]),
    ("CN_ID_CARD", "cn_id_card",
     r"(?<!\d)[1-9]\d{5}(?:18|19|20)\d{2}(?:0[1-9]|1[0-2])"
     r"(?:0[1-9]|[12]\d|3[01])\d{3}[\dXx](?!\d)",
     0.95, ["身份证", "id card"]),
    ("CN_PERSON_LABELLED", "cn_name_labelled",
     r"(?:姓名|联系人|收件人|申请人|负责人)\s*[:：]\s*[\u4e00-\u9fa5·]{2,6}",
     0.85, ["姓名", "联系人"]),
    ("CN_ADDRESS_LABELLED", "cn_address_labelled",
     r"(?:地址|住址)\s*[:：]\s*[^\n，。；;]{6,80}",
     0.85, ["地址", "住址"]),
    ("CN_PASSPORT", "cn_passport_labelled",
     r"(?i)(?:护照(?:号码|号)?|passport(?:\s*(?:no\.?|number))?)"
     r"\s*[:：]?\s*[A-Za-z0-9]{5,17}",
     0.85, ["护照", "passport"]),
)


def _build_engines() -> Tuple[Any, Any]:
    from presidio_analyzer import AnalyzerEngine, Pattern, PatternRecognizer
    from presidio_analyzer.nlp_engine import NlpEngineProvider
    from presidio_anonymizer import AnonymizerEngine

    configuration = {
        "nlp_engine_name": "spacy",
        "models": [{"lang_code": "en", "model_name": "en_core_web_sm"}],
    }
    nlp_engine = NlpEngineProvider(
        nlp_configuration=configuration).create_engine()
    analyzer = AnalyzerEngine(nlp_engine=nlp_engine,
                              supported_languages=["en"])
    for entity, name, regex, score, context in _CN_PATTERNS:
        analyzer.registry.add_recognizer(PatternRecognizer(
            supported_entity=entity, supported_language="en",
            patterns=[Pattern(name=name, regex=regex, score=score)],
            context=context))
    return analyzer, AnonymizerEngine()


def _engines() -> Tuple[Any, Any] | None:
    global _ENGINES, _LOAD_ERROR
    if _ENGINES is not None:
        return _ENGINES
    with _LOCK:
        if _ENGINES is None:
            try:
                _ENGINES = _build_engines()
            except Exception as exc:  # 未装 extra/模型：如实 not_ready
                _LOAD_ERROR = f"{type(exc).__name__}: {exc}"[:300]
                return None
    return _ENGINES


def presidio_status() -> Dict[str, Any]:
    """前端/状态面：真装真跑才 ready，未装如实报。"""
    engines = _engines()
    if engines is None:
        return {"engine": "presidio", "ready": False,
                "error": _LOAD_ERROR or "not installed",
                "install": "pip install jarvis[presidio] + en_core_web_sm"}
    analyzer, _ = engines
    return {"engine": "presidio", "ready": True,
            "recognizers": len(analyzer.registry.recognizers),
            "entities": sorted(analyzer.get_supported_entities())}


def presidio_analyze(text: str) -> List[Dict[str, Any]] | None:
    """官方 analyze 全集；未就绪返回 None（调用方回落唯一权威）。"""
    engines = _engines()
    if engines is None or not isinstance(text, str) or not text:
        return None if engines is None else []
    analyzer, _ = engines
    results = analyzer.analyze(text=text, language="en")
    return [{"entity_type": r.entity_type, "start": r.start,
             "end": r.end, "score": r.score} for r in results]


def presidio_anonymize(text: str) -> str | None:
    """官方 anonymize replace 全集；未就绪返回 None。"""
    engines = _engines()
    if engines is None or not isinstance(text, str):
        return None
    if not text:
        return text
    from presidio_anonymizer.entities import OperatorConfig

    analyzer, anonymizer = engines
    results = analyzer.analyze(text=text, language="en")
    if not results:
        return text
    return anonymizer.anonymize(
        text=text, analyzer_results=results,
        operators={"DEFAULT": OperatorConfig(
            "replace", {"new_value": "[REDACTED]"})}).text
