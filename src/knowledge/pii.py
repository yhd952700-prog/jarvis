"""Knowledge PII policy shell.

Detection engine: Presidio whole official set via
src.common.presidio_pii (analyzer + anonymizer, MIT) when the
[presidio] extra + spaCy model are installed; otherwise the sole
existing authority src.common.redaction. The hand-written regex
detection core that lived here was deleted in the Presidio face —
no second detection authority remains in this module.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Any, Dict, List, Optional, Tuple

REDACTION_TOKEN = "[REDACTED]"


class PIIType(str, Enum):
    EMAIL = "email"
    PHONE = "phone"
    ADDRESS = "address"
    NAME = "name"
    CREDIT_CARD = "credit_card"
    ID_CARD = "id_card"
    PASSPORT = "passport"
    IBAN = "iban"
    LABELLED = "labelled"


@dataclass
class PIIMatch:
    pii_type: PIIType
    detected: bool
    matches: List[str]
    positions: List[Tuple[int, int]]


class PIIResult:
    def __init__(self, detected: bool, pii_types: List[PIIType],
                 matches: Dict[PIIType, PIIMatch], redacted_text: str):
        self.detected = detected
        self.pii_types = pii_types
        self.matches = matches
        self.redacted_text = redacted_text


_ENTITY_TO_TYPE = {
    "EMAIL_ADDRESS": PIIType.EMAIL,
    "PHONE_NUMBER": PIIType.PHONE,
    "CN_MOBILE": PIIType.PHONE,
    "CREDIT_CARD": PIIType.CREDIT_CARD,
    "IBAN_CODE": PIIType.IBAN,
    "CN_ID_CARD": PIIType.ID_CARD,
    "CN_PASSPORT": PIIType.PASSPORT,
    "CN_PERSON_LABELLED": PIIType.NAME,
    "CN_ADDRESS_LABELLED": PIIType.ADDRESS,
    "PERSON": PIIType.NAME,
    "LOCATION": PIIType.ADDRESS,
}

_COUNT_TO_TYPE = {
    "phone": PIIType.PHONE,
    "id_card": PIIType.ID_CARD,
    "bank_card": PIIType.CREDIT_CARD,
    "passport": PIIType.PASSPORT,
    "address": PIIType.ADDRESS,
    "email": PIIType.EMAIL,
    "labelled": PIIType.LABELLED,
}

_PLACEHOLDERS = ("<邮箱>", "<电话>", "<身份证>", "<银行卡>", "<护照>",
                 "<地址>", "<姓名>", "<证件>", "***REDACTED***")


def _str_list(value: Any, default: List[str]) -> List[str]:
    from src.common.knowledge_value import judged_roster

    return judged_roster(value, default)


def _text_or_empty(value: Any) -> str:
    if isinstance(value, str):
        return value
    if isinstance(value, (bytes, bytearray)):
        return bytes(value).decode("utf-8", "replace")
    return ""


class KnowledgePiiPolicy:
    """Access control + PII redaction policy for knowledge operations."""

    def __init__(self,
                 allowed_operations: Optional[List[str]] = None,
                 redact_pii: bool = True,
                 allowed_users: Optional[List[str]] = None) -> None:
        from src.common.knowledge_value import judged_roster

        self.allowed_operations = judged_roster(
            allowed_operations, ["read", "search", "query"])
        # Only an exact False disables redaction; garbage fails closed.
        self.redact_pii = redact_pii is not False
        self.allowed_users = judged_roster(allowed_users, [])

    def check_operation(self, operation: str, user: str) -> bool:
        if not isinstance(operation, str) or not isinstance(user, str):
            return False
        from src.common.knowledge_value import judged_roster

        operations = judged_roster(self.allowed_operations, None)
        users = judged_roster(self.allowed_users, None)
        if operations is None or users is None:
            return False
        if operation not in operations:
            return False
        if users and user not in users:
            return False
        return True

    def redact_text(self, text: str) -> str:
        body = _text_or_empty(text)
        if not self.redact_pii:
            return body
        return self.detect_pii(body).redacted_text

    def detect_pii(self, text: str) -> PIIResult:
        from src.common.redaction import normalize_pii_text

        text = normalize_pii_text(_text_or_empty(text))
        presidio = self._detect_presidio(text)
        if presidio is not None:
            return presidio
        return self._detect_authority(text)

    def _detect_presidio(self, text: str) -> Optional[PIIResult]:
        from src.common.presidio_pii import (
            presidio_analyze, presidio_anonymize)

        found = presidio_analyze(text)
        if found is None:
            return None
        matches: Dict[PIIType, PIIMatch] = {}
        for item in found:
            pii_type = _ENTITY_TO_TYPE.get(item["entity_type"],
                                           PIIType.LABELLED)
            entry = matches.setdefault(
                pii_type, PIIMatch(pii_type, True, [], []))
            entry.matches.append(text[item["start"]:item["end"]])
            entry.positions.append((item["start"], item["end"]))
        redacted = presidio_anonymize(text)
        if redacted is None:
            return None
        # QG P1-1: 就绪路径与 redaction 标注面合流，装增强不回退覆盖。
        authority = self._detect_authority(text)
        for pii_type, entry in authority.matches.items():
            matches.setdefault(pii_type, entry)
        if authority.redacted_text != text:
            redacted = authority.redacted_text
        return PIIResult(bool(matches), list(matches), matches, redacted)

    def _detect_authority(self, text: str) -> PIIResult:
        """Presidio 未装：redaction 唯一权威判定，占位符归一。"""
        from src.common.redaction import (
            find_pii_spans, redact_pii_with_report)

        redacted, counts = redact_pii_with_report(text)
        for placeholder in _PLACEHOLDERS:
            redacted = redacted.replace(placeholder, REDACTION_TOKEN)
        matches: Dict[PIIType, PIIMatch] = {}
        for key, count in counts.items():
            if count:
                pii_type = _COUNT_TO_TYPE[key]
                matches[pii_type] = PIIMatch(pii_type, True, [], [])
        for key, spans in find_pii_spans(text).items():
            pii_type = (PIIType.IBAN if key == "iban"
                        else _COUNT_TO_TYPE.get(key, PIIType.LABELLED))
            entry = matches.setdefault(
                pii_type, PIIMatch(pii_type, True, [], []))
            entry.matches = [text[s:e] for s, e in spans]
            entry.positions = list(spans)
        return PIIResult(bool(matches), list(matches), matches, redacted)


_default_policy: Optional[KnowledgePiiPolicy] = None


def get_knowledge_pii_policy() -> KnowledgePiiPolicy:
    global _default_policy
    if type(_default_policy) is not KnowledgePiiPolicy:
        _default_policy = KnowledgePiiPolicy()
    return _default_policy


def set_knowledge_pii_policy(policy: KnowledgePiiPolicy) -> None:
    global _default_policy
    if type(policy) is not KnowledgePiiPolicy:
        raise TypeError("policy must be a KnowledgePiiPolicy")
    _default_policy = policy


def redact_text(text: str) -> str:
    return get_knowledge_pii_policy().redact_text(text)


def detect_pii(text: str) -> Dict[str, Any]:
    result = get_knowledge_pii_policy().detect_pii(text)
    return {"detected": result.detected,
            "types": [t.value for t in result.pii_types]}


__all__ = [
    "KnowledgePiiPolicy", "PIIType", "PIIMatch", "PIIResult",
    "REDACTION_TOKEN", "get_knowledge_pii_policy",
    "set_knowledge_pii_policy", "redact_text", "detect_pii",
]
