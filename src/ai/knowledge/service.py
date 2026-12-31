"""企业知识库业务层：分类、文档、版本、全文检索与过期管理。

权限口径（与账号体系一致，越权一律中性 404）：

* **读**：``private`` 仅上传者；``team`` 上传者及其祖先账号（根能看整棵子树）；
  ``enterprise`` 所有已登录账号。
* **写/删**：只有文档上传者本人。Agent 拿不到「覆盖」入口 —— 新内容只能成为
  新版本，旧版本正文永久保留。
* **分类管理**：创建者本人；系统预置分类只有根账号能改。

可见性只能**收窄不能放宽**：文档可见性不得宽于所属分类。分类从 ``team`` 调到
``private`` 时，其下文档同步收窄；反向调整不会把历史文档自动放宽。
"""

from __future__ import annotations

import difflib
import hashlib
import logging
import math
import re
import shutil
import sqlite3
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

from src._time import utc_now
from src.common.fulltext_search import (
    FullTextUnavailable,
    ScopedFullTextIndex,
    fingerprint_of,
    tantivy_status,
)
from src.common.hash_chain import sha256_text as _sha256
from src.common.iso_time import parse_iso_datetime
from src.common.expiry_value import days_window_or_none, notice_days_or_default
from src.common.note_value import (
    MAX_KNOWLEDGE_NOTE_CHARS, note_or_none)
from src.common.query_text import like_escape
from src.common.knowledge_value import (
    clean_version_meta, judged_count_or_zero, judged_db_flag,
    judged_identity_or_empty, judged_knowledge_space_id,
    judged_label, judged_max_chars, judged_owners,
    judged_scope_flag, judged_scope_text, judged_text_or_empty,
    judged_version_or_none, judged_visibility_or_private)
from src.common.search_value import (
    search_flag, search_identity_or_none, search_limit,
    search_min_score, search_offset, search_query_or_none)

from .store import (
    knowledge_db_path,
    knowledge_files_dir,
    dumps_tags,
    loads_tags,
    new_id,
    now_iso,
    open_knowledge,
)
from .text import (
    TextExtractionError,
    excerpt,
    extract_content,
    filetype_action,
    fts_query,
    mime_for,
    query_terms,
    segment_text,
    split_chunks,
    suffix_of,
    supported_types,
)
from src.common.policy_value import DOT_SEGMENTS

logger = logging.getLogger(__name__)

VISIBILITY_RANK = {"private": 0, "team": 1, "enterprise": 2}
VISIBILITIES = tuple(VISIBILITY_RANK)

_MAX_TITLE = 300
_MAX_KEY = 200
_MAX_SOURCE_REF = 500
_MAX_TEXT_CHARS = 2_000_000
_MAX_DIFF_CHARS = 20_000


class KnowledgeError(Exception):
    """业务错误：路由层映射为 ``status`` + ``code``。"""

    def __init__(self, message: str, *, code: str = "knowledge_error", status: int = 400):
        super().__init__(message)
        self.code = code
        self.status = status


def not_found() -> KnowledgeError:
    """越权与不存在同形：不泄露「存在但不属于你」。"""
    return KnowledgeError("文档不存在或无权访问", code="not_found", status=404)


def invalid(message: str) -> KnowledgeError:
    return KnowledgeError(message, code="invalid_request", status=422)


def conflict(message: str) -> KnowledgeError:
    return KnowledgeError(message, code="conflict", status=409)


@dataclass(frozen=True)
class Viewer:
    """一次请求的账号视角。由网关注入，业务层不信任请求体里的归属字段。

    ``space_id``：经服务端校验的 Space 上下文（网关
    ``require_space_context``）。``None`` = 未带 Space 的旧账号口径；
    给定（含 ``""`` = 只看 global_legacy）时与账号/可见性取交集、
    精确相等 fail-closed——跨 Space 与 legacy 条目一律不可见，
    ``enterprise`` 可见性也不跨 Space。
    """

    principal: str
    subtree: Tuple[str, ...]
    is_root: bool = False
    space_id: Optional[str] = None

    def __post_init__(self) -> None:
        # 直构形状判定（knowledge-check-b）：容器 principal/space
        # 绝不 repr 匹配/落命名空间、裸串 subtree 绝不子串授权、
        # is_root "false" 绝不真值。垃圾读空/空集/False；
        # 垃圾 space 读不可达哨兵（fail-closed，不进任何 Space）。
        object.__setattr__(self, "principal",
                           judged_scope_text(self.principal) or "")
        object.__setattr__(self, "subtree",
                           judged_owners(self.subtree) or ())
        object.__setattr__(self, "is_root",
                           judged_scope_flag(self.is_root))
        if self.space_id is not None:
            # "" is the explicit global_legacy scope, not garbage.
            # Shadow Space spellings fold to the one Space;
            # namespace/ADS/encoded spellings are unreachable
            # (knowledge-check-j, space authority).
            judged = ("" if type(self.space_id) is str
                      and not self.space_id.strip()
                      else judged_knowledge_space_id(self.space_id))
            object.__setattr__(
                self, "space_id",
                judged if judged is not None else "\x00invalid-space")

    @property
    def owners(self) -> Tuple[str, ...]:
        return self.subtree or ((self.principal,) if self.principal else ())

    @property
    def write_space_id(self) -> str:
        """新写入的 Space 归属：带上下文写该 Space，否则 global_legacy。"""
        return judged_knowledge_space_id(self.space_id) or ""

    def covers_space(self, space_id: Optional[str]) -> bool:
        if self.space_id is None:
            return True
        if space_id is None:
            return self.space_id == ""
        if type(space_id) is str and not space_id.strip():
            return self.space_id == ""
        return judged_knowledge_space_id(space_id) == self.space_id

    def can_see(
        self, owner: str, visibility: str, space_id: Optional[str] = None
    ) -> bool:
        if not self.covers_space(space_id):
            return False
        owner = judged_scope_text(owner) or ""
        if owner and owner == self.principal:
            return True
        # Shadow visibility spellings fold to the one level;
        # garbage reads private (viewer-check: raw compare made
        # a shadow enterprise/team row invisible to everyone).
        level = judged_visibility_or_private(visibility, VISIBILITY_RANK)
        if level == "private":
            return False
        if level == "team":
            return owner in self.owners
        return level == "enterprise"

    def can_write(
        self, owner: str, space_id: Optional[str] = None
    ) -> bool:
        return self.covers_space(space_id) and bool(self.principal) and judged_scope_text(owner) == self.principal


# ---------------------------------------------------------------------------
# 通用小工具
# ---------------------------------------------------------------------------


def _owner_slug(owner: str) -> str:
    return hashlib.sha256(owner.encode("utf-8")).hexdigest()[:16]


def _now() -> str:
    return now_iso()


def _clean_identifier(value: Any, field: str, limit: int) -> str:
    # Exact judged text only: an evil str subclass strip() must
    # never fabricate the identifier, secret/bidi/split-secret
    # text never lands as a project/source identity
    # (knowledge-check-j; knowledge_value authority).
    if value is None or (type(value) is str and not value.strip()):
        return ""
    if type(value) is not str:
        raise invalid(f"{field} 格式不对")
    if len(value.strip()) > limit:
        raise invalid(f"{field} 过长（上限 {limit} 字符）")
    try:
        text = judged_label(value, field, limit)
    except ValueError:
        raise invalid(f"{field} 格式不对") from None
    import unicodedata

    return unicodedata.normalize("NFKC", text)


def _clean_title(value: Any, fallback: str) -> str:
    # Exact judged text: evil strip()/secret/bidi titles refuse;
    # fullwidth titles fold so a shadow spelling cannot pose as
    # a second same-name category/document (knowledge-check-j).
    if value is not None and type(value) is not str:
        raise invalid("标题格式不对")
    if type(value) is str and value.strip():
        try:
            title = judged_label(value, "title", 200000)
        except ValueError:
            raise invalid("标题格式不对") from None
    else:
        title = judged_text_or_empty(fallback)
    import unicodedata

    title = unicodedata.normalize("NFKC", title)
    if not title:
        raise invalid("标题不能为空")
    if len(title) > _MAX_TITLE:
        title = title[:_MAX_TITLE]
    return title


def _normalize_doc_key(value: Any, fallback: str) -> str:
    # Exact judged key, NFKC+casefold one identity; a long key
    # truncates with a digest suffix so two keys differing only
    # past the cap never collide into one document/version
    # (knowledge-check-j).
    if value is not None and type(value) is not str:
        raise invalid("文档标识格式不对")
    if type(value) is str and value.strip():
        try:
            raw = judged_label(value, "doc_key", 200000)
        except ValueError:
            raise invalid("文档标识格式不对") from None
    else:
        raw = judged_text_or_empty(fallback)
    import unicodedata

    raw = unicodedata.normalize("NFKC", raw).casefold()
    if not raw:
        raise invalid("文档标识不能为空")
    if len(raw) > _MAX_KEY:
        digest = hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]
        raw = f"{raw[:_MAX_KEY - 17]}-{digest}"
    return raw


_SPACE_DOC_KEY_PREFIX = "sp:"


def _stored_doc_key(viewer: Viewer, key: str) -> str:
    """doc_key 存储形态：带 Space 时收进 Space 命名空间。

    ``kb_documents`` 历史唯一约束是 ``UNIQUE(owner, doc_key)``；同一
    账号在两个 Space 用同一 doc_key 必须是两份独立文档，不能互相
    覆盖/串读。存储键加 Space 摘要前缀（展示时剥掉），无 Space 时
    与历史口径逐字一致，老行不迁移。
    """
    space = viewer.write_space_id
    if not space:
        return key
    digest = hashlib.sha256(space.encode("utf-8")).hexdigest()[:16]
    return f"{_SPACE_DOC_KEY_PREFIX}{digest}:{key}"


def _display_doc_key(stored: Any) -> str:
    stored = judged_text_or_empty(stored)
    if stored.startswith(_SPACE_DOC_KEY_PREFIX):
        _, _, rest = stored.partition(":")
        _, _, key = rest.partition(":")
        return key or stored
    return stored


def _normalize_visibility(value: Any, default: str) -> str:
    # Exact text, shadow spelling folds to the one level; the
    # stored default is judged too and garbage reads private
    # (never a KeyError crash, never a wider level).
    if value is not None and type(value) is not str:
        raise invalid(f"可见性只能是 {' / '.join(VISIBILITIES)}")
    import unicodedata

    text = unicodedata.normalize(
        "NFKC", (value or "").strip()).casefold()
    if not text:
        return judged_visibility_or_private(default, VISIBILITY_RANK)
    if text not in VISIBILITY_RANK:
        raise invalid(f"可见性只能是 {' / '.join(VISIBILITIES)}")
    return text


def _normalize_expiry(value: Any) -> Optional[str]:
    if value is None:
        return None
    if type(value) is not str:
        raise invalid("过期时间格式不对；用 YYYY-MM-DD 或 ISO 时间")
    import unicodedata

    # Shadow-digit dates fold to the canonical date.
    text = unicodedata.normalize("NFKC", value.strip())
    if not text:
        return None
    try:
        from datetime import date, datetime, time

        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", text):
            parsed = datetime.combine(date.fromisoformat(text), time(23, 59, 59))
        else:
            parsed = parse_iso_datetime(text)
            if parsed.tzinfo is not None:
                parsed = parsed.astimezone(tz=None).replace(tzinfo=None)
    except ValueError as exc:
        raise invalid("过期时间格式不对；用 YYYY-MM-DD 或 ISO 时间") from exc
    # A year-9999 expiry is permanent retention in disguise;
    # cap at ~100 years out (knowledge-check-j).
    from datetime import timedelta

    if parsed > utc_now() + timedelta(days=36525):
        raise invalid("过期时间过远（上限约 100 年）")
    return parsed.replace(microsecond=0).isoformat()


def _parse_stamp(value: Optional[str]):
    if not isinstance(value, str) or not value.strip():
        return None
    try:
        from datetime import datetime

        return datetime.fromisoformat(value.strip())
    except ValueError:
        return None


def expiry_state(expires_at: Optional[str], notice_days: int) -> Tuple[str, Optional[int]]:
    """返回 (状态, 剩余天数)。状态：none / ok / expiring / expired。"""
    if expires_at is None or (isinstance(expires_at, str)
                              and not expires_at.strip()):
        return "none", None
    parsed = _parse_stamp(expires_at)
    if parsed is None:
        # Tampered/garbage expiry fails closed as expired, never
        # reads as no-expiry permanent.
        return "expired", 0
    if parsed.tzinfo is not None:
        from datetime import timezone

        parsed = parsed.astimezone(timezone.utc).replace(tzinfo=None)
    delta = parsed - utc_now()
    if delta.total_seconds() <= 0:
        return "expired", 0
    days = int(math.ceil(delta.total_seconds() / 86400))
    if days <= notice_days_or_default(notice_days):
        return "expiring", days
    return "ok", days


def _like_escape(term: str) -> str:
    return like_escape(term)


# ---------------------------------------------------------------------------
# 分类
# ---------------------------------------------------------------------------


def _category_rows(connection: sqlite3.Connection) -> List[Dict[str, Any]]:
    rows = connection.execute(
        "SELECT * FROM kb_categories ORDER BY sort_order ASC, name ASC"
    ).fetchall()
    return [dict(row) for row in rows]


def _category_map(categories: Iterable[Dict[str, Any]]) -> Dict[str, Dict[str, Any]]:
    return {item["id"]: item for item in categories}


def _descendant_ids(
    categories: Dict[str, Dict[str, Any]], root_id: str, include_self: bool = True
) -> List[str]:
    children: Dict[str, List[str]] = {}
    for item in categories.values():
        parent = item.get("parent_id") or ""
        children.setdefault(parent, []).append(item["id"])
    # Tampered parent cycle must not hang the reader: visit once.
    result: List[str] = [root_id] if include_self else []
    seen = {root_id}
    stack = [root_id]
    while stack:
        current = stack.pop()
        for child in children.get(current, []):
            if child in seen:
                continue
            seen.add(child)
            result.append(child)
            stack.append(child)
    return result


def _breadcrumb(categories: Dict[str, Dict[str, Any]], category_id: Optional[str]) -> List[str]:
    from src.common.navigation_value import breadcrumb_names

    return breadcrumb_names(categories, category_id)


def _can_manage_category(viewer: Viewer, category: Dict[str, Any]) -> bool:
    # 带 Space 上下文时只能管理本 Space 分类；系统分类（global_legacy
    # 分类体系）仍只归根账号，Space 上下文不放宽。
    if not judged_db_flag(category.get("system")) and not viewer.covers_space(
        category.get("space_id")
    ):
        return False
    if category.get("created_by") == viewer.principal:
        return True
    return judged_db_flag(category.get("system")) and viewer.is_root


def _can_see_category(viewer: Viewer, category: Dict[str, Any]) -> bool:
    """分类可见性：系统分类是共享分类体系（无文档内容）恒可见；
    非系统分类须同 Space 上下文（covers_space）且 private 只见自己、
    team 见子树、enterprise 全见。与文档 can_see 同口径。"""
    if judged_db_flag(category.get("system")):
        return True
    if not viewer.covers_space(category.get("space_id")):
        return False
    creator = judged_text_or_empty(category.get("created_by"))
    if creator == viewer.principal:
        return True
    vis = judged_text_or_empty(category.get("visibility")) or "team"
    if vis == "private":
        return False
    if vis == "team":
        return creator in viewer.owners
    return vis == "enterprise"


def _require_visible_category(
    connection: sqlite3.Connection, viewer: Viewer, category_id: str
) -> Dict[str, Any]:
    """猜 category_id 挂载/移动：不存在与不可见同形 404，不泄存在性。"""
    row = connection.execute(
        "SELECT * FROM kb_categories WHERE id = ?", (category_id,)
    ).fetchone()
    if row is None or not _can_see_category(viewer, dict(row)):
        raise not_found()
    return dict(row)


def _require_category(
    connection: sqlite3.Connection, category_id: str
) -> Dict[str, Any]:
    row = connection.execute(
        "SELECT * FROM kb_categories WHERE id = ?", (category_id,)
    ).fetchone()
    if row is None:
        raise invalid("分类不存在")
    return dict(row)


def _rebuild_category_paths(connection: sqlite3.Connection, root_id: str) -> None:
    categories = _category_map(_category_rows(connection))
    stack: List[Tuple[str, str]] = [(root_id, f"/{root_id}")]
    seen = set()
    while stack:
        category_id, path = stack.pop()
        if category_id in seen:
            continue
        seen.add(category_id)
        connection.execute(
            "UPDATE kb_categories SET path = ? WHERE id = ?", (path, category_id)
        )
        for item in categories.values():
            if (item.get("parent_id") or "") == category_id:
                stack.append((item["id"], f"{path}/{item['id']}"))


def create_category(
    viewer: Viewer,
    *,
    name: str,
    parent_id: str = "",
    visibility: str = "team",
    description: str = "",
) -> Dict[str, Any]:
    if parent_id is not None and type(parent_id) is not str:
        raise invalid("父分类标识格式不对")
    parent_id = judged_identity_or_empty(parent_id) \
        if type(parent_id) is str and parent_id.strip() else ""
    clean_name = _clean_title(name, "")
    if len(clean_name) > 80:
        raise invalid("分类名过长（上限 80 字符）")
    vis = _normalize_visibility(visibility, "team")
    now = _now()
    with open_knowledge() as connection:
        parent = ""
        if parent_id:
            parent_row = _require_visible_category(connection, viewer, parent_id)
            parent = parent_row["id"]
        # 同名判定按 Space 物理隔离（P1-7）：他 Space 同名分类
        # 不冲突、不泄漏存在性。
        duplicate = connection.execute(
            "SELECT id FROM kb_categories WHERE COALESCE(parent_id, '') = ?"
            " AND name = ? AND space_id = ?",
            (parent, clean_name, viewer.write_space_id),
        ).fetchone()
        if duplicate is not None:
            raise conflict("同一层级下已有同名分类")
        category_id = new_id("cat")
        path = f"{parent_row['path']}/{category_id}" if parent else f"/{category_id}"
        connection.execute(
            "INSERT INTO kb_categories"
            " (id, name, parent_id, path, description, visibility, created_by,"
            "  space_id, system, sort_order, created_at, updated_at)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, ?, 0, 0, ?, ?)",
            (
                category_id,
                clean_name,
                parent or None,
                path,
                judged_text_or_empty(description),
                vis,
                viewer.principal,
                viewer.write_space_id,
                now,
                now,
            ),
        )
        connection.commit()
        row = connection.execute(
            "SELECT * FROM kb_categories WHERE id = ?", (category_id,)
        ).fetchone()
        assert row is not None
        return _category_view(dict(row), [])


def update_category(
    viewer: Viewer,
    category_id: str,
    *,
    name: Optional[str] = None,
    parent_id: Optional[str] = None,
    visibility: Optional[str] = None,
    description: Optional[str] = None,
) -> Dict[str, Any]:
    with open_knowledge() as connection:
        category = _require_category(connection, category_id)
        if not _can_manage_category(viewer, category):
            raise not_found()
        updates: List[str] = []
        params: List[Any] = []
        if name is not None:
            clean_name = _clean_title(name, category["name"])
            # Sibling-name judgement is Space-isolated like create:
            # another Space's same name neither blocks nor leaks.
            sibling = connection.execute(
                "SELECT id FROM kb_categories WHERE COALESCE(parent_id, '') = ?"
                " AND name = ? AND id <> ? AND space_id = ?",
                (category.get("parent_id") or "", clean_name, category_id,
                 judged_text_or_empty(category.get("space_id"))),
            ).fetchone()
            if sibling is not None:
                raise conflict("同一层级下已有同名分类")
            updates.append("name = ?")
            params.append(clean_name)
        if description is not None:
            updates.append("description = ?")
            params.append(judged_text_or_empty(description))
        moved = False
        if parent_id is not None:
            if type(parent_id) is not str:
                raise invalid("父分类标识格式不对")
            target = judged_identity_or_empty(parent_id) \
                if parent_id.strip() else ""
            if target and target != category_id:
                _require_visible_category(connection, viewer, target)
                descendants = _descendant_ids(
                    _category_map(_category_rows(connection)), category_id
                )
                if target in descendants:
                    raise invalid("不能把分类移动到自己的子分类下")
                updates.append("parent_id = ?")
                params.append(target)
                moved = True
            elif not target:
                updates.append("parent_id = NULL")
                moved = True
        new_visibility = None
        if visibility is not None:
            new_visibility = _normalize_visibility(visibility, category["visibility"])
            updates.append("visibility = ?")
            params.append(new_visibility)
        if not updates:
            return _category_view(category, [])
        updates.append("updated_at = ?")
        params.append(_now())
        params.append(category_id)
        connection.execute(
            f"UPDATE kb_categories SET {', '.join(updates)} WHERE id = ?", params
        )
        if moved:
            _rebuild_category_paths(connection, category_id)
        stored_rank = VISIBILITY_RANK[
            judged_visibility_or_private(category.get("visibility"),
                                         VISIBILITY_RANK)]
        if new_visibility is not None and VISIBILITY_RANK[new_visibility] < stored_rank:
            # 只收窄：把比新可见性更宽的文档同步压到新级别。
            wider = [
                name
                for name, rank in VISIBILITY_RANK.items()
                if rank > VISIBILITY_RANK[new_visibility]
            ]
            placeholders = ", ".join("?" for _ in wider)
            connection.execute(
                f"UPDATE kb_documents SET visibility = ?, updated_at = ?"
                f" WHERE category_id = ? AND visibility IN ({placeholders})",
                [new_visibility, _now(), category_id, *wider],
            )
        connection.commit()
        row = connection.execute(
            "SELECT * FROM kb_categories WHERE id = ?", (category_id,)
        ).fetchone()
        assert row is not None
        return _category_view(dict(row), [])


def delete_category(viewer: Viewer, category_id: str) -> Dict[str, Any]:
    with open_knowledge() as connection:
        category = _require_category(connection, category_id)
        if not _can_manage_category(viewer, category):
            raise not_found()
        children = connection.execute(
            "SELECT COUNT(*) AS n FROM kb_categories WHERE parent_id = ?", (category_id,)
        ).fetchone()["n"]
        if children:
            raise conflict("先删除或移动子分类")
        documents = connection.execute(
            # V8-F8：文档是软删除（行还在，status='deleted'），只数在用的；
            # 否则分类一旦放过文档就永远删不掉（列表计数早已只数 active）。
            "SELECT COUNT(*) AS n FROM kb_documents WHERE category_id = ? AND status = 'active'",
            (category_id,),
        ).fetchone()["n"]
        if documents:
            raise conflict("分类下还有文档，先移走或删除文档")
        connection.execute("DELETE FROM kb_categories WHERE id = ?", (category_id,))
        connection.commit()
        return {"deleted": True, "id": category_id}


def list_categories(viewer: Viewer) -> List[Dict[str, Any]]:
    with open_knowledge() as connection:
        categories = _category_map(_category_rows(connection))
        visibility_clause, params = _visibility_clause(viewer, alias="d")
        counts = {
            row["category_id"]: row["n"]
            for row in connection.execute(
                "SELECT d.category_id, COUNT(*) AS n FROM kb_documents d"
                f" WHERE d.status = 'active' AND {visibility_clause}"
                " GROUP BY d.category_id",
                params,
            ).fetchall()
        }
        # 只下发 viewer 可见分类（此前全量返回名/created_by/space_id，
        # 跨 Space 与他人 private 分类全泄）。父不可见而子可见时子提升为根。
        visible = {
            cat_id: item
            for cat_id, item in categories.items()
            if _can_see_category(viewer, item)
        }
        views = {
            cat_id: _category_view(item, [], counts.get(cat_id, 0))
            for cat_id, item in visible.items()
        }
        roots = []
        for item in visible.values():
            parent = item.get("parent_id") or ""
            if parent and parent in views:
                views[parent]["children"].append(views[item["id"]])
            else:
                roots.append(views[item["id"]])
        return roots


def _category_view(
    row: Dict[str, Any], children: List[Dict[str, Any]], count: int = 0
) -> Dict[str, Any]:
    return {
        "id": judged_identity_or_empty(row.get("id")),
        "name": judged_text_or_empty(row.get("name")),
        "parent_id": judged_identity_or_empty(row.get("parent_id")) or None,
        "visibility": judged_visibility_or_private(
            row.get("visibility"), VISIBILITY_RANK),
        "description": judged_text_or_empty(row.get("description")),
        "created_by": judged_identity_or_empty(row.get("created_by")),
        "space_id": judged_identity_or_empty(row.get("space_id")),
        "system": judged_db_flag(row.get("system")),
        "document_count": judged_count_or_zero(count),
        "children": children,
    }


# ---------------------------------------------------------------------------
# 可见性 SQL
# ---------------------------------------------------------------------------


def _visibility_clause(viewer: Viewer, alias: str = "d") -> Tuple[str, List[Any]]:
    owners = viewer.owners
    placeholders = ", ".join("?" for _ in owners)
    clause = (
        f"(({alias}.visibility = 'private' AND {alias}.owner = ?)"
        f" OR ({alias}.visibility = 'team' AND {alias}.owner IN ({placeholders}))"
        f" OR {alias}.visibility = 'enterprise')"
    )
    params: List[Any] = [viewer.principal, *owners]
    if viewer.space_id is not None:
        clause += f" AND {alias}.space_id = ?"
        params.append(str(viewer.space_id).strip())
    return clause, params


def _visible_documents(
    viewer: Viewer,
    connection: sqlite3.Connection,
    *,
    category_id: Optional[str] = None,
    include_subcategories: bool = True,
    project_id: Optional[str] = None,
    include_expired: bool = False,
) -> Tuple[str, Dict[str, Any]]:
    """拼 WHERE 片段（不含分页），返回 (sql, params)。"""
    # 垃圾身份读无过滤会放大结果集：判定不过直接 422；
    # 开关只认真 True（"false" 不包含过期/子分类）。
    if category_id is not None and \
            search_identity_or_none(category_id) is None:
        raise invalid("分类标识不合法")
    if project_id is not None and \
            search_identity_or_none(project_id) is None:
        raise invalid("项目标识不合法")
    category_id = search_identity_or_none(category_id)
    project_id = search_identity_or_none(project_id)
    include_subcategories = search_flag(include_subcategories)
    include_expired = search_flag(include_expired)
    clauses = ["d.status = 'active'"]
    params: Dict[str, Any] = {"viewer": viewer.principal}
    owners = viewer.owners
    owner_slots = []
    for index, owner in enumerate(owners):
        key = f"owner{index}"
        owner_slots.append(f":{key}")
        params[key] = owner
    clauses.append(
        "((d.visibility = 'private' AND d.owner = :viewer)"
        f" OR (d.visibility = 'team' AND d.owner IN ({', '.join(owner_slots)}))"
        " OR d.visibility = 'enterprise')"
    )
    if viewer.space_id is not None:
        clauses.append("d.space_id = :space_id")
        params["space_id"] = str(viewer.space_id).strip()

    if category_id:
        if include_subcategories:
            all_categories = _category_map(_category_rows(connection))
            if category_id not in all_categories:
                raise invalid("分类不存在")
            ids = _descendant_ids(all_categories, category_id)
            placeholders = ", ".join(f":cat{index}" for index in range(len(ids)))
            clauses.append(f"d.category_id IN ({placeholders})")
            for index, value in enumerate(ids):
                params[f"cat{index}"] = value
        else:
            clauses.append("d.category_id = :category")
            params["category"] = category_id
    if project_id:
        clauses.append("d.project_id = :project")
        params["project"] = project_id
    if not include_expired:
        clauses.append("(d.expires_at IS NULL OR d.expires_at = '' OR d.expires_at >= :now)")
        params["now"] = _now()
    return " AND ".join(clauses), params


# ---------------------------------------------------------------------------
# 文档
# ---------------------------------------------------------------------------


def _document_row(connection: sqlite3.Connection, document_id: str) -> Dict[str, Any]:
    row = connection.execute(
        "SELECT * FROM kb_documents WHERE id = ?", (document_id,)
    ).fetchone()
    if row is None:
        raise not_found()
    return dict(row)


def _version_meta(row: sqlite3.Row) -> Dict[str, Any]:
    # Projection judged in knowledge_value: extracted_text and the
    # on-disk file_path never leave the service.
    return clean_version_meta(dict(row))


def _doc_summary(
    document: Dict[str, Any],
    categories: Dict[str, Dict[str, Any]],
    version: Optional[Dict[str, Any]],
    match: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    state, days = expiry_state(
        document.get("expires_at"),
        notice_days_or_default(document.get("expiry_notice_days")),
    )
    category_id = document.get("category_id")
    breadcrumb = _breadcrumb(categories, category_id)
    summary = {
        "id": judged_identity_or_empty(document.get("id")),
        "title": judged_text_or_empty(document.get("title")),
        "doc_key": _display_doc_key(document.get("doc_key")),
        "owner_account_id": judged_identity_or_empty(document.get("owner")),
        "space_id": judged_identity_or_empty(document.get("space_id")),
        "project_id": judged_identity_or_empty(document.get("project_id")),
        "category_id": judged_identity_or_empty(category_id) or None,
        "category_name": breadcrumb[-1] if breadcrumb else "",
        "category_path": breadcrumb,
        "source_type": judged_text_or_empty(document.get("source_type")),
        "source_ref": judged_text_or_empty(document.get("source_ref")),
        "origin_filename": judged_text_or_empty(
            document.get("origin_filename")),
        "mime": judged_text_or_empty(document.get("mime")),
        "visibility": judged_visibility_or_private(
            document.get("visibility"), VISIBILITY_RANK),
        "tags": loads_tags(document.get("tags")),
        "description": judged_text_or_empty(document.get("description")),
        "current_version": judged_version_or_none(
            document.get("current_version")) or 0,
        "chunk_count": judged_count_or_zero(
            (version or {}).get("chunk_count")),
        "size_bytes": judged_count_or_zero(
            (version or {}).get("size_bytes"), cap=10 ** 15),
        "text_source": judged_text_or_empty(
            (version or {}).get("text_source")),
        "expires_at": judged_text_or_empty(document.get("expires_at")) or None,
        "expiry_notice_days": notice_days_or_default(
            document.get("expiry_notice_days")),
        "expiry_state": state,
        "days_left": days,
        "created_at": judged_text_or_empty(document.get("created_at")) or None,
        "updated_at": judged_text_or_empty(document.get("updated_at")) or None,
    }
    if match:
        summary["match"] = match
    return summary


def _current_version(
    connection: sqlite3.Connection, document: Dict[str, Any]
) -> Optional[Dict[str, Any]]:
    row = connection.execute(
        "SELECT * FROM kb_document_versions WHERE document_id = ? AND version = ?",
        (document["id"],
         judged_version_or_none(document.get("current_version")) or 0),
    ).fetchone()
    return _version_meta(row) if row is not None else None


def _store_file(source: Path, document_id: str, owner: str, version: int, filename: str) -> str:
    suffix = suffix_of(filename)
    target_dir = knowledge_files_dir() / _owner_slug(owner) / document_id
    target_dir.mkdir(parents=True, exist_ok=True)
    target = target_dir / f"v{version}{suffix}"
    if target.exists():
        target = target_dir / f"v{version}_{int(utc_now().timestamp())}{suffix}"
    shutil.move(str(source), str(target))
    return str(target)


def _index_chunks(
    connection: sqlite3.Connection,
    document_id: str,
    version: int,
    title: str,
    chunks: Sequence[Dict[str, Any]],
) -> int:
    connection.execute(
        "DELETE FROM kb_chunk_fts WHERE document_id = ?", (document_id,)
    )
    connection.execute("DELETE FROM kb_chunks WHERE document_id = ?", (document_id,))
    title_seg = segment_text(title)
    inserted = 0
    for chunk in chunks:
        chunk_id = new_id("chk")
        connection.execute(
            "INSERT INTO kb_chunks"
            " (id, document_id, version, chunk_index, text, heading_path, page)"
            " VALUES (?, ?, ?, ?, ?, ?, ?)",
            (
                chunk_id,
                document_id,
                version,
                chunk["index"],
                chunk["text"],
                chunk["heading_path"],
                chunk.get("page"),
            ),
        )
        connection.execute(
            "INSERT INTO kb_chunk_fts (seg, title_seg, chunk_id, document_id)"
            " VALUES (?, ?, ?, ?)",
            (segment_text(chunk["text"]), title_seg, chunk_id, document_id),
        )
        inserted += 1
    return inserted


# ---------------------------------------------------------------------------
# tantivy 词法检索（唯一权威；FTS5 降级保留）
#
# SQLite 是唯一账本；tantivy 索引按 Space 物理隔离、派生可重建。
# 候选 chunk_id 回 SQLite 按可见性 + Space 交集过滤后才呈现，
# 索引不作授权判定。同步两路：账本提交后增量 upsert/delete，
# 检索前指纹核对兜底整 Space 重建（删除/改名/离线变更不留
# 幽灵命中）。tantivy 不可用时调用方回落 FTS5 并在响应注明。
# ---------------------------------------------------------------------------

def _tantivy_root() -> Path:
    import os

    explicit = (os.environ.get("JARVIS_KNOWLEDGE_TANTIVY_DIR") or "").strip()
    if explicit:
        return Path(explicit).expanduser().resolve()
    return Path(knowledge_db_path()).expanduser().resolve().parent / "tantivy_kb"


def _space_fingerprint(connection: sqlite3.Connection, space_id: str) -> str:
    row = connection.execute(
        "SELECT COUNT(*) AS n, COALESCE(MAX(d.updated_at), '') AS latest,"
        " COALESCE(SUM(LENGTH(c.text) + LENGTH(d.title)), 0) AS total_len"
        " FROM kb_chunks c JOIN kb_documents d ON d.id = c.document_id"
        " WHERE d.status = 'active' AND c.version = d.current_version"
        " AND d.space_id = ?",
        (space_id,),
    ).fetchone()
    return fingerprint_of([space_id, row["n"], row["latest"], row["total_len"]])


def _space_index(
    connection: sqlite3.Connection, space_id: str
) -> ScopedFullTextIndex:
    """取该 Space 索引；指纹与账本不一致时整 Space 重建。"""
    index = ScopedFullTextIndex(_tantivy_root(), space_id)
    fingerprint = _space_fingerprint(connection, space_id)
    if index.fingerprint != fingerprint:
        rows = connection.execute(
            "SELECT c.id AS chunk_id, c.document_id AS document_id,"
            " c.text AS text, d.title AS title"
            " FROM kb_chunks c JOIN kb_documents d ON d.id = c.document_id"
            " WHERE d.status = 'active' AND c.version = d.current_version"
            " AND d.space_id = ?",
            (space_id,),
        ).fetchall()
        index.rebuild(
            (
                {
                    "doc_id": row["chunk_id"],
                    "group_id": row["document_id"],
                    "title": row["title"],
                    "body": row["text"],
                }
                for row in rows
            ),
            fingerprint,
        )
    return index


def _tantivy_candidates(
    connection: sqlite3.Connection,
    viewer: Viewer,
    query: str,
    limit: int,
) -> Optional[List[Tuple[str, float]]]:
    """tantivy 候选 [(chunk_id, score)]；不可用返回 None（降级）。

    带 Space 上下文只开该 Space 索引；无上下文（旧账号口径）
    逐个 Space 索引合并，呈现前仍经 SQLite 可见性交集过滤。
    """
    try:
        if viewer.space_id is not None:
            spaces = [str(viewer.space_id).strip()]
        else:
            spaces = [
                str(row["space_id"] or "")
                for row in connection.execute(
                    "SELECT DISTINCT space_id FROM kb_documents"
                    " WHERE status = 'active'"
                ).fetchall()
            ]
        merged: Dict[str, float] = {}
        for space_id in spaces:
            index = _space_index(connection, space_id)
            hits, _total = index.search(query, limit=limit)
            for chunk_id, score in hits:
                if score > merged.get(chunk_id, 0.0):
                    merged[chunk_id] = score
        return sorted(merged.items(), key=lambda item: -item[1])[:limit]
    except FullTextUnavailable as exc:
        logger.warning("enterprise kb: tantivy unavailable, FTS5 fallback: %s", exc)
        return None
    except ValueError:
        # Unreachable judged space (invalid-scope sentinel): no
        # index exists for it; SQLite visibility still filters.
        return []


def _sync_tantivy_document(document_id: str) -> None:
    """账本提交后增量同步一篇文档到其 Space 索引（失败只记日志，
    指纹兜底会在下一次检索时整 Space 重建，不否决入库）。"""
    try:
        with open_knowledge() as connection:
            document = _document_row(connection, document_id)
            space_id = str(document.get("space_id") or "")
            index = ScopedFullTextIndex(_tantivy_root(), space_id)
            if document.get("status") != "active":
                index.delete_group(
                    document_id, _space_fingerprint(connection, space_id))
                return
            rows = connection.execute(
                "SELECT id, text FROM kb_chunks"
                " WHERE document_id = ? AND version = ?",
                (document_id, int(document.get("current_version") or 0)),
            ).fetchall()
            index.upsert_group(
                document_id,
                [
                    {
                        "doc_id": row["id"],
                        "group_id": document_id,
                        "title": document.get("title") or "",
                        "body": row["text"],
                    }
                    for row in rows
                ],
                _space_fingerprint(connection, space_id),
            )
    except Exception as exc:  # noqa: BLE001 - 同步失败不否决账本写入
        logger.warning(
            "enterprise kb: tantivy sync failed document=%s: %s",
            document_id, exc)


def _mirror_to_vector_index(
    viewer: Viewer,
    document_id: str,
    title: str,
    text: str,
) -> Dict[str, Any]:
    """企业库入库后，把同一份正文再写一份进向量索引（0.4.6，5-5）。

    分工：企业库（本模块）是**文档管理主线**（分类/版本/可见性/FTS 全文
    检索）；``src/knowledge`` 的向量库是**语义检索主线**。两边各存一份，
    以企业库为准：向量侧只按 ``enterprise:<document_id>`` 挂一份可搜的
    副本，不反写企业库。向量侧不可用（没配 embedding、模型/维度对不上、
    索引损坏）时**只记日志、不否决本次入库**，调用方在回执里看到
    ``vector_indexed=false`` + 原因；绝不为“看起来入库成功”而编一个
    假的成功标记。重复内容走向量侧自己的内容哈希去重，多次镜像无害。
    """
    try:
        from src.knowledge.documents import get_knowledge_service

        service = get_knowledge_service()
        result = service.ingest(
            text=text,
            doc_id=f"enterprise:{document_id}",
            metadata={
                "document_id": document_id,
                "enterprise_document_id": document_id,
                "title": title,
                "source": "enterprise_kb",
                "space_id": viewer.write_space_id,
            },
            owner_account_id=viewer.principal,
            space_id=viewer.write_space_id or None,
        )
        return {
            "indexed": True,
            "chunks": result.get("chunks"),
            "deduplicated": judged_scope_flag(result.get("deduplicated")) if isinstance(result, dict) else False,
        }
    except Exception as exc:  # noqa: BLE001 - 镜像失败不能否决企业库入库
        logger.warning(
            "enterprise kb: vector mirror failed document=%s: %s",
            document_id,
            exc,
        )
        return {"indexed": False, "reason": type(exc).__name__}


def ingest_file(
    viewer: Viewer,
    *,
    source: Path,
    filename: str,
    title: str = "",
    category_id: str = "",
    doc_key: str = "",
    visibility: str = "",
    project_id: str = "",
    source_ref: str = "",
    description: str = "",
    expires_at: Optional[str] = None,
    expiry_notice_days: int = 30,
    tags: Optional[Sequence[str]] = None,
    note: str = "",
    allow_low_quality: bool = False,
) -> Dict[str, Any]:
    safe_name = Path(filename).name
    if not safe_name or safe_name in DOT_SEGMENTS:
        raise invalid("文件名无效")
    if len(safe_name) > 200:
        raise invalid("文件名过长（上限 200 字符）")
    suffix = suffix_of(safe_name)
    if filetype_action(safe_name) == "unsupported":
        raise TextExtractionError(
            f"不支持的文件类型：{suffix or '未知后缀'}", code="unsupported_file_type", status=415
        )
    extracted = extract_content(
        source, safe_name, description=description, allow_low_quality=allow_low_quality
    )
    text = extracted.text
    if len(text) > _MAX_TEXT_CHARS:
        raise invalid(f"提取正文过长（上限 {_MAX_TEXT_CHARS} 字符），请拆分后上传")
    return _ingest_extracted(
        viewer,
        text=text,
        filename=safe_name,
        source_path=source,
        file_type=extracted.file_type,
        text_source=extracted.text_source,
        title=title or extracted.title or Path(safe_name).stem,
        category_id=category_id,
        doc_key=doc_key,
        visibility=visibility,
        project_id=project_id,
        source_ref=source_ref,
        description=description,
        expires_at=expires_at,
        expiry_notice_days=expiry_notice_days,
        tags=tags,
        note=note,
    )


def ingest_text(
    viewer: Viewer,
    *,
    text: str,
    title: str,
    category_id: str = "",
    doc_key: str = "",
    visibility: str = "",
    project_id: str = "",
    source_ref: str = "",
    description: str = "",
    expires_at: Optional[str] = None,
    expiry_notice_days: int = 30,
    tags: Optional[Sequence[str]] = None,
    note: str = "",
) -> Dict[str, Any]:
    if not isinstance(text, str):
        raise invalid("正文格式不对")
    body = text.strip()
    if not body:
        raise invalid("正文不能为空")
    if len(body) > _MAX_TEXT_CHARS:
        raise invalid(f"正文过长（上限 {_MAX_TEXT_CHARS} 字符）")
    return _ingest_extracted(
        viewer,
        text=body,
        filename="",
        source_path=None,
        file_type="text",
        text_source="manual_text",
        title=title,
        category_id=category_id,
        doc_key=doc_key,
        visibility=visibility,
        project_id=project_id,
        source_ref=source_ref,
        description=description,
        expires_at=expires_at,
        expiry_notice_days=expiry_notice_days,
        tags=tags,
        note=note,
    )


def _is_disk_full_error(exc: BaseException) -> bool:
    """存储异常是否为「磁盘满」：ENOSPC 或 sqlite 的 disk/full 文案。"""
    import errno as _errno

    if isinstance(exc, OSError) and exc.errno == _errno.ENOSPC:
        return True
    message = str(exc).lower()
    return "disk" in message and "full" in message or "no space left" in message


def storage_unavailable(exc: BaseException) -> KnowledgeError:
    """把存储层异常翻成带磁盘语义的 KnowledgeError（R3 F-3）。

    满盘时裸 sqlite3.OperationalError 穿透到网关只会变成通用 500
    「服务内部错误」，用户不知道是磁盘问题、无从自救。磁盘满单独
    给「磁盘空间不足」语义；其余存储异常也明确标注是存储层失败。
    """
    if _is_disk_full_error(exc):
        return KnowledgeError(
            "磁盘空间不足，文档未能保存，请清理磁盘空间后重试",
            code="storage_full",
            status=507,
        )
    return KnowledgeError(
        "知识库存储暂时不可用，文档未能保存，请稍后重试",
        code="storage_unavailable",
        status=503,
    )


def _ingest_extracted(viewer: Viewer, **kwargs) -> Dict[str, Any]:
    """入库入口：存储异常在此统一翻译（实现见 _ingest_extracted_impl）。"""
    try:
        return _ingest_extracted_impl(viewer, **kwargs)
    except KnowledgeError:
        raise
    except (sqlite3.OperationalError, OSError) as exc:
        raise storage_unavailable(exc) from exc


def _ingest_extracted_impl(
    viewer: Viewer,
    *,
    text: str,
    filename: str,
    source_path: Optional[Path],
    file_type: str,
    text_source: str,
    title: str,
    category_id: str,
    doc_key: str,
    visibility: str,
    project_id: str,
    source_ref: str,
    description: str,
    expires_at: Optional[str],
    expiry_notice_days: int,
    tags: Optional[Sequence[str]],
    note: str,
) -> Dict[str, Any]:
    clean_note = note_or_none(note, MAX_KNOWLEDGE_NOTE_CHARS)
    if clean_note is None:
        raise invalid(
            f"版本备注无效（上限 {MAX_KNOWLEDGE_NOTE_CHARS} 字符）")
    clean_title = _clean_title(title, Path(filename).stem if filename else "未命名文档")
    key = _stored_doc_key(
        viewer, _normalize_doc_key(doc_key, filename or clean_title)
    )
    clean_project = _clean_identifier(project_id, "项目标识", _MAX_KEY)
    clean_source_ref = _clean_identifier(source_ref, "来源说明", _MAX_SOURCE_REF)
    expiry = _normalize_expiry(expires_at)
    notice_days = notice_days_or_default(expiry_notice_days)
    content_hash = _sha256(text)
    chunks = split_chunks(text)
    if not chunks:
        raise invalid("提取后没有可索引的正文")

    with open_knowledge() as connection:
        category = None
        if category_id:
            category = _require_visible_category(connection, viewer, category_id)

        existing = connection.execute(
            "SELECT * FROM kb_documents WHERE owner = ? AND doc_key = ?",
            (viewer.principal, key),
        ).fetchone()
        # 新版本默认继承旧可见性；分类更窄时取更窄者。显式放宽一律拒绝。
        if existing is not None:
            default_visibility = judged_visibility_or_private(
                existing["visibility"], VISIBILITY_RANK)
            if category and VISIBILITY_RANK[
                    judged_visibility_or_private(
                        category["visibility"], VISIBILITY_RANK)] < \
                    VISIBILITY_RANK[default_visibility]:
                default_visibility = judged_visibility_or_private(
                    category["visibility"], VISIBILITY_RANK)
        else:
            default_visibility = judged_visibility_or_private(
                category["visibility"], VISIBILITY_RANK) if category else "team"
        vis = _normalize_visibility(visibility, default_visibility)
        if category and VISIBILITY_RANK[vis] > VISIBILITY_RANK[
                judged_visibility_or_private(
                    category["visibility"], VISIBILITY_RANK)]:
            raise invalid("文档可见性不能宽于所属分类")
        if existing is not None and VISIBILITY_RANK[vis] > VISIBILITY_RANK[
                judged_visibility_or_private(
                    existing["visibility"], VISIBILITY_RANK)]:
            raise invalid("新版本不能放宽文档可见性；如需放宽请新建文档")
        now = _now()
        if existing is not None:
            document = dict(existing)
            if document["status"] == "active" and (
                    judged_version_or_none(
                        document.get("current_version")) or 0) > 0:
                current = connection.execute(
                    "SELECT content_hash FROM kb_document_versions"
                    " WHERE document_id = ? AND version = ?",
                    (document["id"], judged_version_or_none(
                        document.get("current_version"))),
                ).fetchone()
                if current is not None and current["content_hash"] == content_hash:
                    summary = _doc_summary(
                        document, _category_map(_category_rows(connection)),
                        _current_version(connection, document),
                    )
                    summary["deduplicated"] = True
                    # 内容没变也补一次镜像：首版入库可能发生在桥接之前。
                    summary["vector_mirror"] = _mirror_to_vector_index(
                        viewer, document["id"], clean_title, text
                    )
                    return summary
            document_id = document["id"]
            version = int(
                connection.execute(
                    "SELECT COALESCE(MAX(version), 0) AS v FROM kb_document_versions"
                    " WHERE document_id = ?",
                    (document_id,),
                ).fetchone()["v"]
            ) + 1
        else:
            document_id = new_id("doc")
            version = 1

        stored_path = ""
        size_bytes = 0
        if source_path is not None:
            size_bytes = source_path.stat().st_size
            stored_path = _store_file(
                source_path, document_id, viewer.principal, version, filename or "upload.bin"
            )
        else:
            size_bytes = len(text.encode("utf-8"))

        tag_json = dumps_tags(tags) if tags is not None else (
            document["tags"] if existing is not None else "[]"
        )
        if existing is None:
            # 先插主表满足版本表外键；current_version 此时已经是本次版本号。
            connection.execute(
                "INSERT INTO kb_documents"
                " (id, owner, space_id, project_id, category_id, doc_key, title,"
                "  current_version, source_type, source_ref, origin_filename, mime,"
                "  visibility, tags, description, expires_at, expiry_notice_days,"
                "  status, created_at, updated_at)"
                " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'active', ?, ?)",
                (
                    document_id,
                    viewer.principal,
                    viewer.write_space_id,
                    clean_project,
                    category["id"] if category else None,
                    key,
                    clean_title,
                    version,
                    "upload" if source_path is not None else "text",
                    clean_source_ref,
                    filename,
                    mime_for(filename) if filename else "text/plain",
                    vis,
                    tag_json,
                    judged_text_or_empty(description),
                    expiry,
                    notice_days,
                    now,
                    now,
                ),
            )
        connection.execute(
            "INSERT INTO kb_document_versions"
            " (id, document_id, version, content_hash, extracted_text, chunk_count,"
            "  file_path, origin_filename, mime, size_bytes, text_source, note,"
            "  created_by, created_at)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                new_id("ver"),
                document_id,
                version,
                content_hash,
                text,
                len(chunks),
                stored_path,
                filename,
                mime_for(filename) if filename else "text/plain",
                size_bytes,
                text_source,
                clean_note,
                viewer.principal,
                now,
            ),
        )
        if existing is not None:
            connection.execute(
                "UPDATE kb_documents SET title = ?, current_version = ?,"
                " source_type = ?, source_ref = ?, origin_filename = ?, mime = ?,"
                " visibility = ?, tags = ?, description = ?, expires_at = ?,"
                " expiry_notice_days = ?, status = 'active', deleted_at = NULL,"
                " updated_at = ?,"
                " category_id = COALESCE(?, category_id),"
                " project_id = CASE WHEN ? <> '' THEN ? ELSE project_id END"
                " WHERE id = ?",
                (
                    clean_title,
                    version,
                    "upload" if source_path is not None else "text",
                    clean_source_ref,
                    filename,
                    mime_for(filename) if filename else "text/plain",
                    vis,
                    tag_json,
                    judged_text_or_empty(description),
                    expiry,
                    notice_days,
                    now,
                    category["id"] if category else None,
                    clean_project,
                    clean_project,
                    document_id,
                ),
            )
        _index_chunks(connection, document_id, version, clean_title, chunks)
        connection.commit()
        _sync_tantivy_document(document_id)
        stored = _document_row(connection, document_id)
        summary = _doc_summary(
            stored,
            _category_map(_category_rows(connection)),
            _current_version(connection, stored),
        )
        summary["deduplicated"] = False
        summary["created"] = existing is None
        summary["file_type"] = file_type
        summary["text_source"] = text_source
        summary["vector_mirror"] = _mirror_to_vector_index(
            viewer, document_id, clean_title, text
        )
        return summary


def list_documents(
    viewer: Viewer,
    *,
    category_id: str = "",
    include_subcategories: bool = True,
    project_id: str = "",
    include_expired: bool = False,
    q: str = "",
    limit: int = 20,
    offset: int = 0,
    expiring_within_days: Optional[int] = None,
) -> Dict[str, Any]:
    limit = search_limit(limit, default=20, high=200)
    offset = search_offset(offset)
    q = search_query_or_none(q) or ""
    with open_knowledge() as connection:
        categories = _category_map(_category_rows(connection))
        where, params = _visible_documents(
            viewer,
            connection,
            category_id=category_id or None,
            include_subcategories=include_subcategories,
            project_id=project_id or None,
            include_expired=include_expired or expiring_within_days is not None,
        )
        rank_map: Dict[str, float] = {}
        match_map: Dict[str, Dict[str, Any]] = {}
        retrieval_mode = "tantivy_bm25"
        if q.strip():
            rank_map, match_map, retrieval_mode = _document_rank_map(
                connection, viewer, q, where, params)
            if not rank_map:
                return {"documents": [], "total": 0, "limit": limit,
                        "offset": offset, "query": q,
                        "retrieval": {"mode": retrieval_mode}}
            placeholders = ", ".join(f":id{index}" for index in range(len(rank_map)))
            where = f"{where} AND d.id IN ({placeholders})"
            for index, document_id in enumerate(rank_map):
                params[f"id{index}"] = document_id
        rows = connection.execute(
            f"SELECT d.* FROM kb_documents d WHERE {where}", params
        ).fetchall()
        documents = [dict(row) for row in rows]
        if expiring_within_days is not None:
            days = days_window_or_none(expiring_within_days)
            if days is None:
                raise invalid("过期窗口天数格式不对")
            documents = [
                item
                for item in documents
                if expiry_state(item.get("expires_at"), days)[0] in ("expired", "expiring")
            ]
        if q.strip():
            documents.sort(key=lambda item: rank_map.get(item["id"], 0.0), reverse=True)
        else:
            documents.sort(
                key=lambda item: judged_text_or_empty(item.get("updated_at")),
                reverse=True)
        total = len(documents)
        page = documents[offset:offset + limit]
        versions: Dict[str, Dict[str, Any]] = {}
        for item in page:
            current = _current_version(connection, item)
            if current is not None:
                versions[item["id"]] = current
        views = [
            _doc_summary(item, categories, versions.get(item["id"]), match_map.get(item["id"]))
            for item in page
        ]
        return {
            "documents": views,
            "total": total,
            "limit": limit,
            "offset": offset,
            "query": q,
            "retrieval": {"mode": retrieval_mode} if q.strip() else None,
        }


def _document_rank_map(
    connection: sqlite3.Connection,
    viewer: Viewer,
    query: str,
    where: str,
    params: Dict[str, Any],
) -> Tuple[Dict[str, float], Dict[str, Dict[str, Any]], str]:
    """返回 ({document_id: 分数}, {document_id: 最佳片段}, mode)。

    tantivy 为词法检索权威；不可用降级 FTS5；两者无命中再
    LIKE 兜底。mode 如实标实际走的引擎。
    """
    candidates = _tantivy_candidates(connection, viewer, query, 2000)
    if candidates:
        score_by_chunk = dict(candidates)
        placeholders = ", ".join(
            f":chk{index}" for index in range(len(candidates)))
        chunk_params = {
            f"chk{index}": chunk_id
            for index, (chunk_id, _score) in enumerate(candidates)
        }
        rows = connection.execute(
            "SELECT c.id AS chunk_id, c.document_id AS document_id,"
            " c.text AS text, c.heading_path AS heading_path, c.page AS page"
            " FROM kb_chunks c JOIN kb_documents d ON d.id = c.document_id"
            f" WHERE c.id IN ({placeholders}) AND {where}"
            " AND c.version = d.current_version",
            {**params, **chunk_params},
        ).fetchall()
        scores: Dict[str, float] = {}
        matches: Dict[str, Dict[str, Any]] = {}
        for row in sorted(
                rows, key=lambda r: -score_by_chunk.get(r["chunk_id"], 0.0)):
            document_id = row["document_id"]
            raw = score_by_chunk.get(row["chunk_id"], 0.0)
            score = round(raw / (raw + 1.0), 4) if raw > 0 else 0.0
            if score > scores.get(document_id, 0.0):
                scores[document_id] = score
            if document_id not in matches:
                matches[document_id] = {
                    "excerpt": excerpt(row["text"], query),
                    "heading_path": row["heading_path"] or "",
                    "page": row["page"],
                }
        if scores:
            return scores, matches, "tantivy_bm25"
    if candidates is not None:
        scores, matches = _like_rank_map(connection, viewer, query, where, params)
        return scores, matches, "like_fallback"
    expression = fts_query(query)
    if expression is None:
        return {}, {}, "like_fallback"
    sql = (
        "SELECT c.document_id AS document_id, c.text AS text, c.heading_path AS heading_path,"
        " c.page AS page, bm25(kb_chunk_fts, 1.0, 3.0) AS rank"
        " FROM kb_chunk_fts"
        " JOIN kb_chunks c ON c.id = kb_chunk_fts.chunk_id"
        " JOIN kb_documents d ON d.id = c.document_id"
        f" WHERE kb_chunk_fts MATCH :expr AND {where}"
        " ORDER BY rank ASC LIMIT 2000"
    )
    try:
        rows = connection.execute(sql, {**params, "expr": expression}).fetchall()
    except sqlite3.OperationalError:
        scores, matches = _like_rank_map(connection, viewer, query, where, params)
        return scores, matches, "like_fallback"
    if not rows:
        scores, matches = _like_rank_map(connection, viewer, query, where, params)
        return scores, matches, "like_fallback"
    scores: Dict[str, float] = {}
    matches: Dict[str, Dict[str, Any]] = {}
    for row in rows:
        document_id = row["document_id"]
        score = _normalize_score(-float(row["rank"]))
        if score > scores.get(document_id, 0.0):
            scores[document_id] = score
        if document_id not in matches:
            matches[document_id] = {
                "excerpt": excerpt(row["text"], query),
                "heading_path": row["heading_path"] or "",
                "page": row["page"],
            }
    return scores, matches, "fts5_bm25"


def _like_rank_map(
    connection: sqlite3.Connection,
    viewer: Viewer,
    query: str,
    where: str,
    params: Dict[str, Any],
) -> Tuple[Dict[str, float], Dict[str, Dict[str, Any]]]:
    """FTS5 不可用/无命中时的降级：LIKE 词法匹配，分数=命中词占比。"""
    terms = query_terms(query)
    if not terms:
        return {}, {}
    clauses = []
    like_params = dict(params)
    for index, term in enumerate(terms):
        clauses.append(
            f"(c.text LIKE :like{index} ESCAPE '\\' OR d.title LIKE :like{index} ESCAPE '\\')"
        )
        like_params[f"like{index}"] = f"%{_like_escape(term)}%"
    rows = connection.execute(
        "SELECT c.document_id AS document_id, c.text AS text, c.heading_path AS heading_path,"
        " c.page AS page"
        " FROM kb_chunks c JOIN kb_documents d ON d.id = c.document_id"
        f" WHERE ({' OR '.join(clauses)}) AND {where}"
        " LIMIT 2000",
        like_params,
    ).fetchall()
    scores: Dict[str, float] = {}
    matches: Dict[str, Dict[str, Any]] = {}
    for row in rows:
        document_id = row["document_id"]
        lowered = (row["text"] or "").lower()
        hits = sum(1 for term in terms if term in lowered)
        score = round(hits / max(1, len(terms)), 4)
        if score > scores.get(document_id, 0.0):
            scores[document_id] = score
        if document_id not in matches:
            matches[document_id] = {
                "excerpt": excerpt(row["text"], query),
                "heading_path": row["heading_path"] or "",
                "page": row["page"],
            }
    return scores, matches


def _normalize_score(raw: float) -> float:
    """BM25 分数 -> 0..1。只用于展示排序强弱，不是概率。"""
    if raw <= 0:
        return 0.0
    return round(min(1.0, 1.0 - math.exp(-raw / 8.0)), 4)


def search(
    viewer: Viewer,
    query: str,
    *,
    category_id: str = "",
    include_subcategories: bool = True,
    project_id: str = "",
    top_k: int = 8,
    include_expired: bool = False,
    min_score: float = 0.0,
) -> Dict[str, Any]:
    # search-check-b：入口形状先判定（search_value 唯一权威）。
    # 垃圾 query/category/project 422 不崩、不进 SQL 绑参；
    # include_expired="false" 不再真值包含过期文档。
    text = search_query_or_none(query)
    if not text:
        raise invalid("检索词不能为空")
    if category_id not in ("", None) and \
            search_identity_or_none(category_id) is None:
        raise invalid("分类标识不合法")
    if project_id not in ("", None) and \
            search_identity_or_none(project_id) is None:
        raise invalid("项目标识不合法")
    category_id = search_identity_or_none(category_id) or ""
    project_id = search_identity_or_none(project_id) or ""
    include_subcategories = search_flag(include_subcategories)
    include_expired = search_flag(include_expired)
    min_score = search_min_score(min_score)
    top_k = search_limit(top_k, default=8, high=50)
    with open_knowledge() as connection:
        where, params = _visible_documents(
            viewer,
            connection,
            category_id=category_id or None,
            include_subcategories=include_subcategories,
            project_id=project_id or None,
            include_expired=include_expired,
        )
        # tantivy 词法检索权威；不可用（candidates=None）降级
        # FTS5，tantivy 可用但无候选再 LIKE 兜底。mode/note
        # 如实标实际引擎，不冒充。
        candidates = _tantivy_candidates(
            connection, viewer, text, max(top_k * 20, 200))
        tantivy_scores: Dict[str, float] = {}
        mode = "fts5_bm25"
        rows: List[sqlite3.Row] = []
        if candidates:
            tantivy_scores = dict(candidates)
            placeholders = ", ".join(
                f":chk{index}" for index in range(len(candidates)))
            chunk_params = {
                f"chk{index}": chunk_id
                for index, (chunk_id, _score) in enumerate(candidates)
            }
            fetched = connection.execute(
                "SELECT c.id AS chunk_id, c.document_id AS document_id,"
                " c.text AS text, c.heading_path AS heading_path,"
                " c.page AS page, c.version AS version, d.title AS title,"
                " d.owner AS owner, d.space_id AS space_id,"
                " d.category_id AS category_id, d.source_type AS source_type,"
                " d.source_ref AS source_ref,"
                " d.origin_filename AS origin_filename,"
                " d.expires_at AS expires_at,"
                " d.expiry_notice_days AS expiry_notice_days,"
                " NULL AS rank, 0.0 AS score"
                " FROM kb_chunks c"
                " JOIN kb_documents d ON d.id = c.document_id"
                f" WHERE c.id IN ({placeholders}) AND {where}"
                " AND c.version = d.current_version",
                {**params, **chunk_params},
            ).fetchall()
            rows = sorted(
                fetched,
                key=lambda r: -tantivy_scores.get(r["chunk_id"], 0.0),
            )[:top_k]
            if rows:
                mode = "tantivy_bm25"
        expression = fts_query(text)
        if not rows and candidates is None and expression is not None:
            sql = (
                "SELECT c.id AS chunk_id, c.document_id AS document_id, c.text AS text,"
                " c.heading_path AS heading_path, c.page AS page, c.version AS version,"
                " d.title AS title, d.owner AS owner, d.space_id AS space_id, d.category_id AS category_id,"
                " d.source_type AS source_type, d.source_ref AS source_ref,"
                " d.origin_filename AS origin_filename, d.expires_at AS expires_at,"
                " d.expiry_notice_days AS expiry_notice_days,"
                " bm25(kb_chunk_fts, 1.0, 3.0) AS rank"
                " FROM kb_chunk_fts"
                " JOIN kb_chunks c ON c.id = kb_chunk_fts.chunk_id"
                " JOIN kb_documents d ON d.id = c.document_id"
                f" WHERE kb_chunk_fts MATCH :expr AND {where}"
                " AND c.version = d.current_version"
                " ORDER BY rank ASC LIMIT :limit"
            )
            try:
                rows = connection.execute(
                    sql, {**params, "expr": expression, "limit": top_k}
                ).fetchall()
            except sqlite3.OperationalError:
                rows = []
                mode = "like_fallback"
        elif not rows and candidates is None:
            mode = "like_fallback"
        if not rows:
            if mode in ("fts5_bm25", "tantivy_bm25"):
                mode = "like_fallback"
            rows, _ = _like_hits(connection, viewer, text, where, params, top_k)
        categories = _category_map(_category_rows(connection))
        hits = []
        for row in rows:
            state, days = expiry_state(
                row["expires_at"],
                notice_days_or_default(row["expiry_notice_days"]))
            if row["chunk_id"] in tantivy_scores:
                raw = tantivy_scores[row["chunk_id"]]
                score = round(raw / (raw + 1.0), 4) if raw > 0 else 0.0
            elif "rank" in row.keys() and row["rank"] is not None:
                score = _normalize_score(-float(row["rank"]))
            else:
                score = float(row["score"] or 0.0)
            if score < min_score:
                continue
            breadcrumb = _breadcrumb(categories, row["category_id"])
            hits.append(
                {
                    "chunk_id": row["chunk_id"],
                    "document_id": row["document_id"],
                    "title": row["title"],
                    "score": score,
                    "text": row["text"],
                    "excerpt": excerpt(row["text"], text),
                    "heading_path": row["heading_path"] or "",
                    "page": row["page"],
                    "version": judged_version_or_none(row["version"]) or 0,
                    "owner_account_id": row["owner"],
                    "space_id": row["space_id"] or "",
                    "category_id": row["category_id"],
                    "category_path": breadcrumb,
                    "source_type": row["source_type"] or "",
                    "source_ref": row["source_ref"] or "",
                    "origin_filename": row["origin_filename"] or "",
                    "expires_at": row["expires_at"],
                    "expiry_state": state,
                    "days_left": days,
                }
            )
        has_documents = connection.execute(
            f"SELECT 1 FROM kb_documents d WHERE {where} LIMIT 1", params
        ).fetchone()
        status = "ok" if hits else "no_relevant"
        reason = None if hits else ("empty_corpus" if has_documents is None else "below_threshold")
        return {
            "query": text,
            "count": len(hits),
            "hits": hits,
            "retrieval": {
                "mode": mode,
                "status": status,
                "reason": reason,
                "top_score": hits[0]["score"] if hits else None,
                "note": (
                    "词法检索（tantivy + 中文 bigram + BM25），不是语义相似度"
                    if mode == "tantivy_bm25"
                    else "tantivy 不可用，已降级为 FTS5 中文 bigram BM25"
                    " 词法检索，不是语义相似度"
                    if mode == "fts5_bm25"
                    else "全文索引未命中，已降级为关键词匹配"
                ),
            },
        }


def _like_hits(
    connection: sqlite3.Connection,
    viewer: Viewer,
    query: str,
    where: str,
    params: Dict[str, Any],
    top_k: int,
) -> Tuple[List[sqlite3.Row], str]:
    terms = query_terms(query)
    if not terms:
        return [], "like_fallback"
    clauses = []
    like_params = dict(params)
    for index, term in enumerate(terms):
        clauses.append(
            f"(c.text LIKE :like{index} ESCAPE '\\' OR d.title LIKE :like{index} ESCAPE '\\')"
        )
        like_params[f"like{index}"] = f"%{_like_escape(term)}%"
    rows = connection.execute(
        "SELECT c.id AS chunk_id, c.document_id AS document_id, c.text AS text,"
        " c.heading_path AS heading_path, c.page AS page, c.version AS version,"
        " d.title AS title, d.owner AS owner, d.space_id AS space_id, d.category_id AS category_id,"
        " d.source_type AS source_type, d.source_ref AS source_ref,"
        " d.origin_filename AS origin_filename, d.expires_at AS expires_at,"
        " d.expiry_notice_days AS expiry_notice_days,"
        " 0.5 AS score"
        " FROM kb_chunks c JOIN kb_documents d ON d.id = c.document_id"
        f" WHERE ({' OR '.join(clauses)}) AND {where}"
        " AND c.version = d.current_version"
        f" LIMIT {int(top_k)}",
        like_params,
    ).fetchall()
    return list(rows), "like_fallback"


def get_document(viewer: Viewer, document_id: str, *, include_text: bool = True) -> Dict[str, Any]:
    with open_knowledge() as connection:
        document = _document_row(connection, document_id)
        if document.get("status") != "active" or not viewer.can_see(
            document["owner"], document["visibility"], document.get("space_id")
        ):
            raise not_found()
        categories = _category_map(_category_rows(connection))
        versions = [
            _version_meta(row)
            for row in connection.execute(
                "SELECT * FROM kb_document_versions WHERE document_id = ?"
                " ORDER BY version DESC",
                (document_id,),
            ).fetchall()
        ]
        current = _current_version(connection, document)
        summary = _doc_summary(document, categories, current)
        summary["versions"] = versions
        if judged_scope_flag(include_text) and current is not None:
            row = connection.execute(
                "SELECT extracted_text FROM kb_document_versions"
                " WHERE document_id = ? AND version = ?",
                (document_id,
                 judged_version_or_none(
                     document.get("current_version")) or 0),
            ).fetchone()
            text = row["extracted_text"] if row is not None and isinstance(
                row["extracted_text"], str) else ""
            summary["text"] = text[:20_000]
            summary["text_truncated"] = len(text) > 20_000
        summary["can_write"] = viewer.can_write(document["owner"], document.get("space_id"))
        return summary


def get_version(
    viewer: Viewer, document_id: str, version: int, *, max_chars: int = 20_000
) -> Dict[str, Any]:
    with open_knowledge() as connection:
        document = _document_row(connection, document_id)
        if document.get("status") != "active" or not viewer.can_see(
            document["owner"], document["visibility"], document.get("space_id")
        ):
            raise not_found()
        judged = judged_version_or_none(version)
        if judged is None:
            raise not_found()
        row = connection.execute(
            "SELECT * FROM kb_document_versions WHERE document_id = ? AND version = ?",
            (document_id, judged),
        ).fetchone()
        if row is None:
            raise not_found()
        raw = dict(row)
        text = raw.get("extracted_text")
        text = text if isinstance(text, str) else ""
        cap = judged_max_chars(max_chars)
        data = clean_version_meta(raw)
        data["text"] = text[:cap]
        data["text_truncated"] = len(text) > cap
        data["is_current"] = judged == judged_version_or_none(
            document.get("current_version"))
        return data


def diff_versions(
    viewer: Viewer, document_id: str, from_version: int, to_version: int
) -> Dict[str, Any]:
    with open_knowledge() as connection:
        document = _document_row(connection, document_id)
        if document.get("status") != "active" or not viewer.can_see(
            document["owner"], document["visibility"], document.get("space_id")
        ):
            raise not_found()
        judged_from = judged_version_or_none(from_version)
        judged_to = judged_version_or_none(to_version)
        if judged_from is None or judged_to is None:
            raise not_found()
        texts: Dict[int, str] = {}
        for version in (judged_from, judged_to):
            row = connection.execute(
                "SELECT extracted_text FROM kb_document_versions"
                " WHERE document_id = ? AND version = ?",
                (document_id, version),
            ).fetchone()
            if row is None:
                raise not_found()
            raw_text = row["extracted_text"]
            texts[version] = raw_text if isinstance(raw_text, str) else ""
        old = texts[judged_from].splitlines()
        new = texts[judged_to].splitlines()
        unified = list(
            difflib.unified_diff(
                old, new, fromfile=f"v{judged_from}", tofile=f"v{judged_to}", lineterm="", n=2
            )
        )
        added = sum(1 for line in unified if line.startswith("+") and not line.startswith("+++"))
        removed = sum(1 for line in unified if line.startswith("-") and not line.startswith("---"))
        body = "\n".join(unified)
        return {
            "document_id": document_id,
            "from_version": judged_from,
            "to_version": judged_to,
            "added_lines": added,
            "removed_lines": removed,
            "changed": bool(unified),
            "unified": body[:_MAX_DIFF_CHARS],
            "truncated": len(body) > _MAX_DIFF_CHARS,
        }


def update_document(
    viewer: Viewer,
    document_id: str,
    *,
    title: Optional[str] = None,
    category_id: Optional[str] = None,
    visibility: Optional[str] = None,
    expires_at: Optional[str] = None,
    clear_expiry: bool = False,
    expiry_notice_days: Optional[int] = None,
    tags: Optional[Sequence[str]] = None,
    description: Optional[str] = None,
    project_id: Optional[str] = None,
    source_ref: Optional[str] = None,
) -> Dict[str, Any]:
    with open_knowledge() as connection:
        document = _document_row(connection, document_id)
        if not viewer.can_write(document["owner"], document.get("space_id")) or document.get("status") != "active":
            raise not_found()
        updates: List[str] = []
        params: List[Any] = []
        new_title: Optional[str] = None
        if title is not None:
            new_title = _clean_title(title, document["title"])
            updates.append("title = ?")
            params.append(new_title)
        target_category = document.get("category_id")
        if category_id is not None:
            if not isinstance(category_id, str):
                raise invalid("分类标识格式不对")
            target_category = category_id.strip() or None
            if target_category:
                _require_visible_category(connection, viewer, target_category)
            updates.append("category_id = ?")
            params.append(target_category)
        if visibility is not None:
            vis = _normalize_visibility(visibility, document["visibility"])
            category = (
                _require_category(connection, target_category) if target_category else None
            )
            if category and VISIBILITY_RANK[vis] > VISIBILITY_RANK[
                    judged_visibility_or_private(
                        category.get("visibility"), VISIBILITY_RANK)]:
                raise invalid("文档可见性不能宽于所属分类")
            if judged_visibility_or_private(
                    document.get("visibility"),
                    VISIBILITY_RANK) == "private" and vis != "private":
                raise invalid("私有文档只能由本人保持私有，不能扩大可见范围")
            updates.append("visibility = ?")
            params.append(vis)
        if judged_scope_flag(clear_expiry):
            updates.append("expires_at = NULL")
        elif expires_at is not None:
            updates.append("expires_at = ?")
            params.append(_normalize_expiry(expires_at))
        if expiry_notice_days is not None:
            judged_days = days_window_or_none(expiry_notice_days)
            if judged_days is None:
                raise invalid("过期提醒天数格式不对")
            updates.append("expiry_notice_days = ?")
            params.append(judged_days)
        if tags is not None:
            updates.append("tags = ?")
            params.append(dumps_tags(tags))
        if description is not None:
            updates.append("description = ?")
            params.append(judged_text_or_empty(description))
        if project_id is not None:
            updates.append("project_id = ?")
            params.append(_clean_identifier(project_id, "项目标识", _MAX_KEY))
        if source_ref is not None:
            updates.append("source_ref = ?")
            params.append(_clean_identifier(source_ref, "来源说明", _MAX_SOURCE_REF))
        if not updates:
            raise invalid("没有需要更新的字段")
        updates.append("updated_at = ?")
        params.append(_now())
        params.append(document_id)
        connection.execute(
            f"UPDATE kb_documents SET {', '.join(updates)} WHERE id = ?", params
        )
        if new_title is not None and new_title != document["title"]:
            # 改名断引用：FTS title_seg 是入库时按旧标题分词落的
            # （bm25 权重 3.0），不跟改名则新标题搜不到、旧标题
            # 仍命中。同事务更新，与 tantivy sync 同口径。
            connection.execute(
                "UPDATE kb_chunk_fts SET title_seg = ? WHERE document_id = ?",
                (segment_text(new_title), document_id),
            )
        connection.commit()
        _sync_tantivy_document(document_id)
        stored = _document_row(connection, document_id)
        return _doc_summary(
            stored,
            _category_map(_category_rows(connection)),
            _current_version(connection, stored),
        )


def delete_document(viewer: Viewer, document_id: str) -> Dict[str, Any]:
    """软删除：正文版本与原件保留在库里，索引与列表立即消失。"""
    with open_knowledge() as connection:
        document = _document_row(connection, document_id)
        if not viewer.can_write(document["owner"], document.get("space_id")) or document.get("status") != "active":
            raise not_found()
        now = _now()
        connection.execute(
            "UPDATE kb_documents SET status = 'deleted', deleted_at = ?, updated_at = ?"
            " WHERE id = ?",
            (now, now, document_id),
        )
        connection.execute(
            "DELETE FROM kb_chunk_fts WHERE document_id = ?", (document_id,)
        )
        connection.execute("DELETE FROM kb_chunks WHERE document_id = ?", (document_id,))
        connection.commit()
        _sync_tantivy_document(document_id)
        # 同步清掉入库时建的向量镜像（enterprise:<document_id>），否则
        # knowledge_vectors 里留孤儿 chunk，语义检索还能搜到已删文档
        # （2026-11-12 审计核实第 15 条）。镜像失败只记日志、不否决删除，
        # 与入库侧 _mirror_to_vector_index 的策略一致。
        vector_mirror_removed = _remove_vector_mirror(viewer, document)
        return {
            "deleted": True,
            "id": document_id,
            "deleted_at": now,
            "vector_mirror_removed": vector_mirror_removed,
        }


def _remove_vector_mirror(viewer: Viewer, document: Dict[str, Any]) -> bool:
    """删向量侧 ``enterprise:<document_id>`` 镜像；失败返回 False（只记日志）。

    按镜像写入时的 owner+Space 命名空间定位并带 Space scope 删除：
    跨 Space 同名镜像互不影响，删不到也只记日志。"""
    document_id = str(document["id"])
    try:
        from src.knowledge.documents import (
            KnowledgeScope,
            get_knowledge_service,
            scoped_document_id,
        )

        space = str(document.get("space_id") or "").strip()
        scoped_id = scoped_document_id(
            viewer.principal, f"enterprise:{document_id}", space or None
        )
        outcome = get_knowledge_service().delete_document(
            scoped_id,
            scope=KnowledgeScope(
                principal=viewer.principal,
                owners=(viewer.principal,),
                include_unowned=False,
                owns_legacy=False,
                space_id=viewer.space_id,
            ),
        )
        if not outcome.get("deleted") and viewer.space_id is None:
            # 历史镜像可能以裸 id 写入（owner 前缀上线前）：无 Space
            # 上下文时兜底清一次；带 Space 时绝不裸删（防跨 Space）。
            outcome = get_knowledge_service().delete_document(
                f"enterprise:{document_id}"
            )
        return judged_scope_flag(outcome.get("deleted")) if isinstance(outcome, dict) else False
    except Exception as exc:  # noqa: BLE001 - 镜像清理失败不能否决企业库删除
        logger.warning(
            "enterprise kb: vector mirror removal failed document=%s: %s",
            document_id,
            exc,
        )
        return False


def expiring_documents(viewer: Viewer, *, days: int = 30, limit: int = 100) -> Dict[str, Any]:
    judged_days = days_window_or_none(days)
    if judged_days is None:
        raise invalid("过期窗口天数格式不对")
    days = judged_days
    with open_knowledge() as connection:
        where, params = _visible_documents(viewer, connection, include_expired=True)
        rows = connection.execute(
            "SELECT d.expires_at, d.expiry_notice_days FROM kb_documents d"
            f" WHERE {where} AND d.expires_at IS NOT NULL AND d.expires_at <> ''",
            params,
        ).fetchall()
        counts = {"expired": 0, "expiring": 0}
        for row in rows:
            state, _ = expiry_state(
                row["expires_at"],
                notice_days_or_default(row["expiry_notice_days"]))
            if state in counts:
                counts[state] += 1
    result = list_documents(
        viewer,
        include_expired=True,
        limit=limit,
        expiring_within_days=days,
    )
    return {
        "days": days,
        "counts": counts,
        "documents": result["documents"],
        "total": result["total"],
    }


def document_file_info(
    viewer: Viewer, document_id: str, version: Optional[int] = None
) -> Tuple[Path, str, str]:
    """返回 (原件路径, 原始文件名, MIME)。纯文本入库的版本没有原件。"""
    with open_knowledge() as connection:
        document = _document_row(connection, document_id)
        if document.get("status") != "active" or not viewer.can_see(
            document["owner"], document["visibility"], document.get("space_id")
        ):
            raise not_found()
        target_version = judged_version_or_none(version) if version is not None \
            else judged_version_or_none(document.get("current_version"))
        if target_version is None:
            raise not_found()
        row = connection.execute(
            "SELECT file_path, origin_filename, mime FROM kb_document_versions"
            " WHERE document_id = ? AND version = ?",
            (document_id, target_version),
        ).fetchone()
        if row is None:
            raise not_found()
        stored = Path(row["file_path"] or "")
        # DB 里的 file_path 也做包含校验：被篡改/历史脏数据指向库外
        # 一律按无原件处理，绝不把任意本机文件当原件下载。
        try:
            stored.resolve().relative_to(knowledge_files_dir().resolve())
        except (ValueError, OSError):
            raise KnowledgeError(
                "该版本没有原件（纯文本入库），只有提取后的正文",
                code="file_not_stored",
                status=404,
            )
        if not row["file_path"] or not stored.is_file():
            raise KnowledgeError(
                "该版本没有原件（纯文本入库），只有提取后的正文",
                code="file_not_stored",
                status=404,
            )
        return (stored,
                judged_text_or_empty(row["origin_filename"]) or stored.name,
                judged_text_or_empty(row["mime"])
                or "application/octet-stream")


def document_file_path(viewer: Viewer, document_id: str, version: Optional[int] = None) -> Path:
    return document_file_info(viewer, document_id, version)[0]


def status_counts(viewer: Viewer) -> Dict[str, Any]:
    with open_knowledge() as connection:
        where, params = _visible_documents(viewer, connection)
        total = connection.execute(
            f"SELECT COUNT(*) AS n FROM kb_documents d WHERE {where}", params
        ).fetchone()["n"]
        chunks = connection.execute(
            "SELECT COALESCE(SUM(v.chunk_count), 0) AS n FROM kb_documents d"
            " JOIN kb_document_versions v ON v.document_id = d.id"
            " AND v.version = d.current_version"
            f" WHERE {where}",
            params,
        ).fetchone()["n"]
        categories = sum(
            1
            for item in _category_map(_category_rows(connection)).values()
            if _can_see_category(viewer, item)
        )
        expiring = expiring_documents(viewer, days=30, limit=200)
        return {
            "documents": int(total),
            "chunks": int(chunks),
            "categories": int(categories),
            "expired": expiring["counts"]["expired"],
            "expiring": expiring["counts"]["expiring"],
            "store": knowledge_db_path(),
            "retrieval": tantivy_status(),
            "supported_types": supported_types(),
        }


__all__ = [
    "KnowledgeError",
    "Viewer",
    "VISIBILITIES",
    "conflict",
    "create_category",
    "delete_category",
    "delete_document",
    "diff_versions",
    "document_file_path",
    "expiring_documents",
    "expiry_state",
    "get_document",
    "get_version",
    "ingest_file",
    "ingest_text",
    "invalid",
    "list_categories",
    "list_documents",
    "not_found",
    "search",
    "status_counts",
    "update_category",
    "update_document",
]
