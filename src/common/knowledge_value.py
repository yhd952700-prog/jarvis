"""知识形状判定唯一权威（knowledge-check 20261226）。

KnowledgeScope 的 include_unowned/owns_legacy/unowned_writes
``"false"`` 绝不真值读成放行无归属文档、owners 裸串绝不子串
匹配、容器 principal/space 绝不 repr 匹配、scoped id 容器
owner/space 绝不铸 repr 命名空间、命中文本容器绝不 repr 骑行、
对外 metadata 敏感键绝不骑行、S2 平台模型直构垃圾绝不照存、
mock 发送绝不假报 sent。通用旗标/文本判定委托 upgrade_value。
"""
from __future__ import annotations
from typing import Any, Optional
from src.common.upgrade_value import judged_flag, judged_required_text

__all__ = [
    "clean_metadata",
    "judged_content",
    "judged_enum",
    "judged_label",
    "judged_optional_label",
    "judged_owners",
    "judged_page",
    "judged_scope_flag",
    "judged_scope_text",
    "scope_text_or_raise",
    "judged_tags",
    "judged_text_or_empty",
    "judged_confidence",
    "judged_db_flag",
    "judged_identity_or_empty",
    "judged_score_or_none",
    "judged_count_or_zero",
    "judged_qualified_indices",
    "clean_knowledge_source",
    "clean_knowledge_hit",
    "judged_knowledge_space",
    "judged_knowledge_method",
    "judged_knowledge_params",
    "knowledge_error_parts",
    "judged_roster",
    "judged_store_copy",
    "judged_version_or_none",
    "judged_max_chars",
    "judged_visibility_or_private",
    "clean_version_meta",
]
_SENSITIVE = {
    "token",
    "approval_id",
    "password",
    "secret",
    "api_key",
    "apikey",
    "authorization",
    "credential",
    "credentials",
    "private_key",
    "access_token",
    "refresh_token",
}


def judged_scope_flag(value: Any) -> bool:
    return judged_flag(value)


def judged_scope_text(value: Any) -> Optional[str]:
    if value is None:
        return None
    text = judged_required_text(value)
    return text.strip() if text else None


def scope_text_or_raise(value: Any, what: str) -> str:
    if value is None:
        return ""
    if not isinstance(value, str):
        raise ValueError(f"invalid knowledge {what}")
    return value.strip()


def judged_owners(value: Any) -> Optional[tuple]:
    if value is None:
        return None
    if not isinstance(value, (tuple, list)):
        return ()
    out = []
    for item in value:
        text = judged_scope_text(item)
        if text:
            out.append(text)
    return tuple(out)


def judged_label(value: Any, what: str, cap: int = 200) -> str:
    text = judged_required_text(value)
    if text is None or len(text.strip()) > cap:
        raise ValueError(f"invalid knowledge {what}")
    return text.strip()


def judged_optional_label(value: Any, what: str, cap: int = 200) -> Optional[str]:
    if value is None:
        return None
    return judged_label(value, what, cap)


def judged_content(value: Any, cap: int = 200000) -> str:
    text = judged_required_text(value)
    if text is None or len(text) > cap:
        raise ValueError("invalid knowledge content")
    return text


def judged_enum(value: Any, enum_cls: Any, what: str) -> Any:
    if isinstance(value, enum_cls):
        return value
    if isinstance(value, str):
        try:
            return enum_cls(value.strip())
        except ValueError:
            pass
    raise ValueError(f"invalid knowledge {what}")


def judged_page(value: Any) -> Optional[int]:
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0 or value > 100000:
        return None
    return value


def _clean(value: Any, depth: int = 0) -> Any:
    if depth > 6:
        return None
    if isinstance(value, dict):
        return {
            str(k): _clean(v, depth + 1)
            for k, v in value.items()
            if isinstance(k, str) and k.lower() not in _SENSITIVE
        }
    if isinstance(value, (list, tuple)):
        return [_clean(v, depth + 1) for v in value[:100]]
    if isinstance(value, (str, int, float, bool)) or value is None:
        return value
    return None


def clean_metadata(value: Any) -> dict:
    if value is None:
        return {}
    if not isinstance(value, dict):
        raise ValueError("invalid knowledge metadata")
    return _clean(value)


def judged_text_or_empty(value: Any) -> str:
    """真文本 strip，None/垃圾读空（绝不 str() 容器骑行）。"""
    if value is None:
        return ""
    text = judged_required_text(value)
    return text.strip() if text else ""


def judged_tags(value: Any, cap: int = 50, chars: int = 64) -> list:
    """标签只认 list/tuple 真文本项，裸串/容器项丢弃，有界。"""
    if not isinstance(value, (list, tuple)):
        return []
    out = []
    for item in value:
        text = judged_text_or_empty(item)
        if text:
            out.append(text[:chars])
        if len(out) >= cap:
            break
    return out


def judged_confidence(value: Any) -> float:
    """confidence 只认真有限数（bool/NaN/inf/串拒绝），钳 0..1。"""
    import math
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError("invalid knowledge confidence")
    number = float(value)
    if not math.isfinite(number):
        raise ValueError("invalid knowledge confidence")
    return max(0.0, min(number, 1.0))


def judged_db_flag(value: Any) -> bool:
    """DB 旗标只认真 True 或整数 1；"false"/"true"/2/容器 False。"""
    return value is True or (type(value) is int and value == 1)


def judged_identity_or_empty(value: Any, cap: int = 256) -> str:
    """身份/空间只认真文本有界，容器/数字读空（不铸 repr 命名空间）。"""
    text = judged_text_or_empty(value)
    return text[:cap] if len(text) <= cap else ""


def judged_score_or_none(value: Any) -> Optional[float]:
    """分数只认真有限数，bool/NaN/inf/串/容器读 None。"""
    import math
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    number = float(value)
    return number if math.isfinite(number) else None


def judged_count_or_zero(value: Any, cap: int = 1000000) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        return 0
    return value if 0 <= value <= cap else 0


def judged_qualified_indices(value: Any, total: int) -> list:
    """合格下标只认 list 真 int 且在界内；负数/越界/bool/裸串丢弃。"""
    if not isinstance(value, list):
        return []
    out = []
    for item in value[:100]:
        if type(item) is int and 0 <= item < total and item not in out:
            out.append(item)
    return out


def clean_knowledge_source(hit: Any, preview_chars: int = 200) -> dict:
    """引用投影判定：容器 id/文本/score/index 绝不 repr 骑行。"""
    if not isinstance(hit, dict):
        hit = {}
    metadata = hit.get("metadata") if isinstance(hit.get("metadata"), dict) else {}
    chunk_id = judged_identity_or_empty(hit.get("doc_id")) or judged_identity_or_empty(hit.get("chunk_id"))
    document_id = judged_identity_or_empty(metadata.get("document_id")) or judged_identity_or_empty(hit.get("document_id")) \
        or chunk_id.split("#", 1)[0]
    index = metadata.get("chunk_index", hit.get("chunk_index"))
    text = hit.get("text") if isinstance(hit.get("text"), str) else (hit.get("snippet") if isinstance(hit.get("snippet"), str) else "")
    snippet = text if len(text) <= preview_chars else \
        text[:preview_chars].rstrip() + "…"
    return {
        "document_id": document_id,
        "chunk_id": chunk_id,
        "chunk_index": index if type(index) is int and 0 <= index <= 1000000 else None,
        "score": judged_score_or_none(hit.get("score")),
        "snippet": snippet,
    }


def clean_knowledge_hit(hit: Any) -> dict:
    """工具面命中判定：文本/id/score 真形，metadata 敏感键剥离。"""
    if not isinstance(hit, dict):
        return {}
    metadata = hit.get("metadata")
    clean_meta = clean_metadata(metadata) if isinstance(metadata, dict) else {}
    doc_id = judged_identity_or_empty(hit.get("doc_id")) or None
    return {
        "chunk_id": doc_id,
        "document_id": judged_identity_or_empty(
            clean_meta.get("document_id")) or doc_id,
        "score": judged_score_or_none(hit.get("score")),
        "text": hit.get("text") if isinstance(hit.get("text"), str) else "",
        "metadata": clean_meta,
    }


# knowledge-check-d: knowledge dual-engine contract adapters
# (abstention/chunk/filetype/gate) took tampered shapes straight
# through: container space secret repr into the IPC envelope, huge
# space rode, unhashable method crashed, unknown method echoed,
# bare params crashed, secret params rode, non-mapping
# response/error crashed unwrap while container error repr rode,
# transport/sidecar exceptions echoed raw, garbage envelopes
# touched the sidecar, non-mapping outcome crashed. Judgement
# delegates to failure_value; garbage fails closed, no echo.


def judged_knowledge_space(value: Any) -> Optional[str]:
    """Bounded single-token envelope Space; garbage reads None."""
    from src.common.failure_value import failure_space_or_none
    return failure_space_or_none(value)


def judged_knowledge_method(value: Any, methods: Any) -> Optional[str]:
    from src.common.failure_value import failure_method_or_none
    return failure_method_or_none(value, methods)


def judged_knowledge_params(value: Any) -> Optional[dict]:
    """Real mapping params, secret-named keys dropped; else None."""
    from src.common.failure_value import failure_params_or_none
    return failure_params_or_none(value)


def knowledge_error_parts(error: Any, label: str) -> dict:
    """Judged error parts; neutral message carries the core label."""
    from src.common.failure_value import failure_error_parts
    parts = failure_error_parts(error)
    if parts["message"] == "model failure core refused":
        parts["message"] = f"{label} core refused"
    return parts


# knowledge-check-e: authority registry returned live dicts (caller
# mutation rewrote the registry), garbage store id echoed into
# KeyError, pii/security rosters tampered to a bare string matched
# by substring (user "ali" passed an "alice" roster), dict rosters
# matched by key, evil user.id property crashed with raw echo,
# tampered default pii policy crashed redaction, subclass policy
# faked redaction. Roster judgement is the sole authority here.


def judged_roster(value: Any, default: Any = ()) -> list:
    """Roster only as exact text entries; a bare string is ONE
    entry (never substring-matchable), dict/garbage reads the
    judged default, non-text entries dropped, bounded."""
    if isinstance(value, str):
        return [value] if value else list(default or ())
    if isinstance(value, (list, tuple, set, frozenset)):
        items = [v for v in value if isinstance(v, str) and v]
        return items[:1000] if items else list(default or ())
    # Garbage shape (dict/container): default None = fail closed.
    return None if default is None else list(default)


def judged_store_copy(store: Any) -> dict:
    """Registry row copy: callers can never mutate the registry."""
    if not isinstance(store, dict):
        return {}
    return {k: v for k, v in store.items() if isinstance(k, str)}


# knowledge-check-f: enterprise service residual shapes -- version
# views leaked the on-disk file_path, garbage version/days/category
# shapes crashed int()/.strip()/SQL binding, clear_expiry="false"
# cleared expiry, tampered current_version/counts crashed readers,
# tampered text fields rode raw. Judgement lives here only.


def judged_version_or_none(value: Any) -> Optional[int]:
    """Document version only as exact int in [1, 1_000_000];
    bool/str/container/float/negative read None (neutral 404)."""
    if type(value) is not int:
        return None
    return value if 1 <= value <= 1000000 else None


def judged_max_chars(value: Any, default: int = 20000) -> int:
    """Text cap only as exact int in [0, 2_000_000]; a negative
    cap reads 0 (never a negative slice dropping the tail),
    garbage reads the default."""
    if type(value) is not int:
        return default
    return max(0, min(value, 2000000))


def judged_visibility_or_private(value: Any, allowed: Any) -> str:
    """Stored visibility only as a known exact text; tampered
    rows read the narrowest level, never ride raw."""
    text = judged_text_or_empty(value).lower()
    return text if text in allowed else "private"


def clean_version_meta(row: Any) -> dict:
    """Version row projection: extracted_text and the on-disk
    file_path never leave the service; counts/text judged."""
    data = dict(row) if isinstance(row, dict) else {}
    return {
        "id": judged_identity_or_empty(data.get("id")),
        "document_id": judged_identity_or_empty(data.get("document_id")),
        "version": judged_version_or_none(data.get("version")) or 0,
        "content_hash": judged_text_or_empty(data.get("content_hash")),
        "chunk_count": judged_count_or_zero(data.get("chunk_count")),
        "origin_filename": judged_text_or_empty(
            data.get("origin_filename")),
        "mime": judged_text_or_empty(data.get("mime")),
        "size_bytes": judged_count_or_zero(
            data.get("size_bytes"), cap=10 ** 15),
        "text_source": judged_text_or_empty(data.get("text_source")),
        "note": judged_text_or_empty(data.get("note")),
        "created_by": judged_identity_or_empty(data.get("created_by")),
        "created_at": judged_text_or_empty(data.get("created_at")) or None,
    }
