"""Knowledge-base security policy used by the RAG pipeline.

Provides retrieval validation, PII filtering, and security-event auditing so
the RAG flow can refuse disallowed retrievals and redact sensitive content
before it reaches the LLM or the caller.
"""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)

POLICY_VERSION = "2026.09.S2"


class KnowledgeSecurityPolicy:
    """Access-control / PII policy for knowledge-base retrieval and answers."""

    def __init__(
        self,
        allowed_operations: Optional[List[str]] = None,
        redact_pii: bool = True,
        allowed_users: Optional[List[str]] = None,
    ) -> None:
        self.policy_version = POLICY_VERSION
        # Bare string is one entry, never a substring-matchable roster.
        from .pii import _str_list

        self.allowed_operations = _str_list(
            allowed_operations, ["read", "search", "query"])
        # Only an exact False disables redaction; garbage fails closed.
        self.redact_pii = redact_pii is not False
        self.allowed_users = _str_list(allowed_users, [])

    def validate_retrieval(self, user: Any, docs: List[Any]) -> Dict[str, Any]:
        """Decide whether `user` may retrieve `docs`.

        Returns a dict with ``allowed`` (bool) and ``reason`` (str | None).
        """
        try:
            user_id = getattr(user, "id", user)
        except Exception:
            # Evil id property: neutral deny, raw error never echoes.
            return {"allowed": False, "reason": "user not permitted to retrieve"}
        if not isinstance(user_id, str) or not user_id:
            return {"allowed": False, "reason": "user not permitted to retrieve"}
        # Re-judge roster: bare-string tamper must not substring-match.
        from src.common.knowledge_value import judged_roster

        users = judged_roster(self.allowed_users, None)
        if users is None:
            return {"allowed": False, "reason": "user not permitted to retrieve"}
        if users and user_id not in users:
            return {"allowed": False, "reason": "user not permitted to retrieve"}
        return {"allowed": True, "reason": None}

    def filter_content(self, text: str) -> str:
        """Redact PII from `text`; returns the text unchanged when disabled.

        Fail-closed: if redaction itself raises, the original text must never
        reach the caller/LLM. We replace it with an explicit marker so the
        failure is visible instead of silently leaking the raw content.
        """
        if not self.redact_pii:
            return text if isinstance(text, str) else ""
        if not text:
            return text if isinstance(text, str) else ""
        if isinstance(text, (bytes, bytearray)):
            text = bytes(text).decode("utf-8", "replace")
        elif not isinstance(text, str):
            logger.error(
                "knowledge PII redaction refused non-text shape: %s",
                type(text).__name__,
            )
            return "[内容已屏蔽：PII 脱敏失败，未输出原文]"
        try:
            from .pii import redact_text

            return redact_text(text)
        except Exception as exc:  # pragma: no cover - defensive
            logger.error(
                "knowledge PII redaction failed; refusing to return raw text: %s",
                exc,
            )
            self.audit_security_event({
                "event": "pii_redaction_failed",
                "error": type(exc).__name__,
                "status": "fail_closed",
            })
            return "[内容已屏蔽：PII 脱敏失败，未输出原文]"

    def audit_security_event(self, event: Dict[str, Any]) -> None:
        """Record a security-relevant event (retrieval / filter / deny).

        The event is redacted before it reaches the log: an audit trail
        must not become the place the raw PII survives."""
        if isinstance(event, dict):
            from src.common.redaction import redact_pii_obj

            safe: Any = redact_pii_obj(event)
        else:
            safe = {"event_shape": type(event).__name__}
        logger.info(
            "knowledge_security_event policy_version=%s %s",
            self.policy_version,
            safe,
        )
