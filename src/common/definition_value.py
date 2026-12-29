"""定义形状判定唯一权威（definition-check 2026-12-27）。

工作流定义适配结果与错误码定义/注册表共用本判定：核心结果只留
白名单键、变量 secret 键丢弃、身份以已判定入参为准；枚举只认
真枚举或其名/值文本；注册表篡改形状读空；消息参数 secret 键
丢弃。通用判定委托 registry_value / error_value / log_value，
不另立副本。垃圾 fail-closed，容器 repr（含 secret）永不骑行。
"""
from __future__ import annotations

from enum import Enum
from typing import Any, Dict, Optional, Type

from src.common.error_value import judged_error_extra
from src.common.log_value import judged_jsonable
from src.common.redaction import redact_text
from src.common.registry_value import (
    error_code_or_none, flag_or_none, http_status_or_none,
    registry_optional_text_or_none, registry_text_or_none)

__all__ = [
    "clean_definition_outcome", "clean_message_params",
    "definition_code_identity", "definition_code_or_none",
    "definition_details", "definition_flag", "definition_http_status",
    "definition_message", "definition_optional_text", "definition_text",
    "judged_enum", "registry_rows",
]


def _bad_string_value(text: str) -> bool:
    """Labelled / space-token / secret-shaped string value.

    definition-check-c: ``my pin is 1234`` / ``teacher
    account:alice`` / ``team nu11`` / a bare secret-shaped
    token rode params/details/variables and node/edge/trigger
    text into storage and formatted messages while the report
    params face already dropped them.  Judgement delegates to
    the mascot labelled/space-token/secret authorities;
    prose (bank account explained / token count 5), model
    names and read:docs guides keep.
    """
    from src.common.mascot_value import (
        _labelled_bad_text, _secret_shaped,
        _space_token_identity_refused)
    return _labelled_bad_text(text) \
        or _space_token_identity_refused(text) \
        or _secret_shaped(text)


def _deep_clean(node: Any, _depth: int = 0) -> Any:
    """Drop synonym/leet sensitive keys + shadow duplicate keys.

    Plaintext-field judgement delegates to privacy, key identity
    to the retention shadow-word authority (definition-check-b:
    magic_link/passw0rd/invite_code and 4uthor beside author
    rode variables/params/details and node/edge/trigger config
    into storage while other faces already dropped them).
    author/token_count/country_code keep; first spelling wins.
    Exact containers only; strings redacted; labelled /
    space-token / secret-shaped string values drop their
    field/item (definition-check-c).
    """
    if _depth > 12:
        return None
    if type(node) is dict:
        from src.common.privacy_value import _is_plaintext_field
        from src.common.retention_value import shadow_word
        out: Dict[str, Any] = {}
        seen = set()
        for key, item in list(node.items())[:1000]:
            identity = ""
            if type(key) is str:
                # Generic key/value are ordinary mapping keys
                # (memory-check-i exemption), not credentials.
                if key.casefold() not in ("key", "value") and \
                        _is_plaintext_field(key):
                    continue
                identity = shadow_word(key)
                if identity and identity in seen:
                    continue
            if type(item) is str and _bad_string_value(item):
                continue
            if identity:
                seen.add(identity)
            out[key] = _deep_clean(item, _depth + 1)
        return out
    if type(node) is list:
        return [_deep_clean(item, _depth + 1)
                for item in node[:1000]
                if not (type(item) is str
                        and _bad_string_value(item))]
    if type(node) is str:
        return None if _bad_string_value(node) \
            else redact_text(node)
    return node


def _clean_mapping(value: Any) -> Dict[str, Any]:
    if not isinstance(value, dict):
        return {}
    # ci47: deep-clean first.  log-check-d made judged_jsonable
    # null labelled/space-token string values, so cleaning
    # after it kept ``[None, "ok", None]`` where the definition
    # contract drops the bad items/fields outright (the
    # definition-check-c test was hidden behind the ci47
    # collection cascade and never ran).  _bad_string_value is
    # a superset of the log labelled/space-token judgement, so
    # nothing the deep pass keeps is nulled by the log pass;
    # evil subclasses pass through the exact-container deep
    # pass untouched and are judged by judged_jsonable.
    deep = _deep_clean(value)
    cleaned = judged_jsonable(deep, redact=redact_text)
    return cleaned if type(cleaned) is dict else {}


_DEFINITION_KEYS = frozenset({
    "schema_version", "name", "description", "enabled", "variables",
    "nodes", "edges", "triggers", "owner_account_id", "created_by",
})


def clean_definition_outcome(definition: Dict[str, Any],
                             owner: str, creator: str) -> Dict[str, Any]:
    """白名单键 + 变量清洗 + 身份以已判定入参覆盖核心回吐。"""
    out = {k: v for k, v in definition.items() if k in _DEFINITION_KEYS}
    if "variables" in out:
        out["variables"] = _clean_mapping(out.get("variables"))
    # definition-check-b: secret keys/text inside nodes/edges/
    # triggers, secret description and garbage enabled rode the
    # whitelist into storage; judge them here, shape preserved.
    for key in ("nodes", "edges", "triggers"):
        if key in out:
            cleaned = _deep_clean(out[key])
            out[key] = cleaned if type(cleaned) is list else []
    if "name" in out:
        out["name"] = definition_optional_text(out["name"])
    if "description" in out:
        out["description"] = definition_optional_text(out["description"])
    if "enabled" in out:
        out["enabled"] = definition_flag(out["enabled"])
    if "schema_version" in out:
        # definition-check-c: garbage/container/bool/huge
        # schema_version rode the whitelist verbatim (secret
        # text included); judgement delegates to the workflow
        # version authority, garbage reads 1 (graph parity).
        from src.common.workflow_value import (
            workflow_version_or_none)
        judged = workflow_version_or_none(out["schema_version"])
        out["schema_version"] = judged if judged is not None else 1
    out["owner_account_id"] = owner
    out["created_by"] = creator
    return out


def _namespace_tail(text: str) -> Optional[str]:
    """Single namespace prefix tail (definition-check-c).

    ``account:high`` / ``severity:high`` /
    ``ErrorSeverity.HIGH`` / ``enabled:true`` read phantom
    beside the wrapped/leet spellings already reading the
    true word.  One alphabetic head + one ``:``/``.``/``/``
    separator only; multi-separator and pipe spellings are
    garbage, not a namespace.
    """
    for sep in (":", ".", "/"):
        if text.count(sep) == 1:
            head, tail = text.split(sep)
            if head.isalpha() and tail:
                return tail
            return None
    return None


def judged_enum(value: Any, enum_cls: Type[Enum],
                default: Optional[Enum] = None) -> Optional[Enum]:
    if isinstance(value, enum_cls):
        return value
    if isinstance(value, str):
        text = value.strip()
        tail = _namespace_tail(text)
        if tail is not None:
            judged = judged_enum(tail, enum_cls)
            if judged is not None:
                return judged
        # definition-check-b: wrapped/leet spellings ([HIGH] /
        # h1gh / HIGH。 / «auth» / 4uth) read phantom and fell
        # back to defaults; shadow-word judgement delegates to
        # retention, garbage still reads the default.
        from src.common.retention_value import shadow_word
        # 1 is l/i ambiguous (h1gh); second leet candidate, as
        # on the knowledge face.
        leet = text.translate(str.maketrans(
            {"@": "a", "$": "s", "3": "e", "0": "o", "1": "i",
             "5": "s", "7": "t", "!": "i"}))
        shadows = {shadow_word(text), shadow_word(leet)} - {""}
        for member in enum_cls:
            if text == member.name or text == str(member.value) or \
                    text.casefold() == member.name.casefold() or \
                    text.casefold() == str(member.value).casefold() or \
                    shadows & {shadow_word(member.name),
                               shadow_word(str(member.value))}:
                return member
    return default


def definition_code_or_none(value: Any) -> Optional[str]:
    return error_code_or_none(value)


def definition_code_identity(value: Any) -> str:
    """One code identity across case/wrapped spellings.

    definition-check-b: A_CODE/a_code registered as two codes
    and a wrapped lookup ([A_CODE]) missed the stored code.
    Identity delegates to the retention shadow-word authority.
    """
    if type(value) is not str or len(value) > 512:
        return ""
    from src.common.retention_value import shadow_word
    return shadow_word(value)


def definition_text(value: Any, default: str) -> str:
    judged = registry_text_or_none(value)
    if judged is not None:
        return judged
    # definition-check-c配套: a quoted-placeholder template
    # ("Parameter '{name}' is invalid: {reason}") was refused
    # as secret-shaped by the text authority while the
    # template authority keeps it; placeholder-stripped text
    # re-judges by the same registry authority, and labelled /
    # space-token / secret templates still read the default.
    if type(value) is str and "{" in value and "}" in value:
        import re
        stripped = re.sub(r"\{[^{}]*\}", "x", value)
        if not any(_bad_string_value(part) for part in
                   re.findall(r"\{([^{}]*)\}", value)) \
                and not _bad_string_value(stripped) \
                and registry_text_or_none(stripped) is not None:
            return value
    return default


def definition_optional_text(value: Any) -> str:
    judged = registry_optional_text_or_none(value)
    return judged if judged is not None else ""


def definition_http_status(value: Any) -> int:
    judged = http_status_or_none(value)
    return judged if judged is not None else 500


def definition_flag(value: Any) -> bool:
    judged = flag_or_none(value)
    if judged is not None:
        return judged
    if type(value) is str:
        from src.common.retention_value import shadow_word
        tail = _namespace_tail(value.strip())
        shadow = shadow_word(tail if tail is not None else value)
        if shadow in ("true", "yes", "on"):
            return True
        if shadow in ("false", "no", "off"):
            return False
    return False


def definition_details(value: Any) -> Dict[str, Any]:
    # Deep-clean first, same ci47 reason as _clean_mapping:
    # judged_error_extra nulls bad list items instead of
    # dropping them.
    deep = judged_error_extra(_deep_clean(value))
    return deep if type(deep) is dict else {}


def definition_message(value: Any) -> str:
    return definition_text(value, "An error occurred")


def clean_message_params(value: Any) -> Dict[str, Any]:
    return _clean_mapping(value)


def registry_rows(value: Any) -> Dict[str, Any]:
    # Exact dict only: an evil dict subclass tampered into the
    # store crashed count/list/to_dict and threw its secret
    # (definition-check-b); tampered shapes read empty.
    return value if type(value) is dict else {}
