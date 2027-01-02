"""全文检索唯一出口（tantivy，MIT，Rust 引擎 Python 绑定）。

分工与唯一权威（2026-12-20 be-add2 分片 C，Hughes 全部批准）：

* **SQLite 是唯一账本**。知识库文档/分块、会话消息的真相只在
  SQLite；tantivy 与 FTS5 都是可删除、可重建的派生索引，
  任何写入都不起源于索引，不存在双写真相冲突。
* **tantivy 是知识库词法检索权威**（可用时）：企业知识库
  ``search`` / ``list_documents(q=...)`` 的候选与 BM25 排序走
  本模块；索引按 Space 物理隔离（一个 Space 一个索引目录），
  候选回 SQLite 按账号可见性 + Space 交集过滤后才呈现，
  索引本身不作授权判定。
* **FTS5 降级保留**：tantivy 未安装/索引损坏时知识库回落
  FTS5 bigram BM25，响应 ``retrieval.mode`` 与 note 如实注明
  降级，不冒充 tantivy 命中。会话检索同走本模块（按 owner
  物理隔离）；tantivy 不可用时回落既有 FTS5/逐行扫描并注明。
* 分词仍归 ``src/common/search_tokens.py`` 唯一权威：索引文本
  与查询词都先经它切成中文 bigram + 拉丁词，再交给 tantivy，
  不引入第二套分词。标题字段 boost 高于正文（与 FTS5 标题
  列加权同口径）。
* 同步：调用方在账本提交后增量 upsert/delete；另有指纹
  （fingerprint）兜底——账本指纹与索引记录不一致时整 Space/
  owner 重建，删除/改名/离线期间的变更都不会留下幽灵命中。
  索引目录可整体删除，下一次检索按账本重建。

本模块是全仓唯一 ``import tantivy`` 的地方（单出口）。

Daily entry landed patrol-entry-wiring10: text-tools
``fulltext-check`` reports tantivy_status (real-backend
cutover still owed).
"""

from __future__ import annotations
from .atomic_write import read_bounded_text

import hashlib
import json
import logging
import re
import shutil
import threading
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

from .index_value import (
    clamped_limit_or_none,
    fingerprint_bytes,
    fingerprint_text_or_none,
    fulltext_hit_or_none,
    identity_or_none,
    judged_index_meta,
    meta_extra_or_empty,
    path_text_or_none,
    query_text_or_none,
    scope_id_or_none,
    validated_index_docs,
)
from .search_tokens import query_terms, segment_text

logger = logging.getLogger(__name__)

_lock = threading.RLock()

#: 索引 schema 版本：字段变更时 bump，旧索引指纹不符自动重建。
SCHEMA_VERSION = 1


class FullTextUnavailable(RuntimeError):
    """tantivy 不可用（未安装/索引损坏）；调用方降级并注明。"""


def _load_tantivy():
    try:
        import tantivy
    except Exception as exc:  # noqa: BLE001 - 缺失即降级，不阻断检索
        raise FullTextUnavailable(
            f"tantivy 未安装或不可用（{type(exc).__name__}）"
        ) from exc
    return tantivy


def tantivy_status() -> Dict[str, Any]:
    """检索引擎状态（设置/状态面呈现；不可用如实标，不编造）。"""
    try:
        _load_tantivy()
    except FullTextUnavailable as exc:
        return {
            "engine": "tantivy",
            "available": False,
            "mode": "fts5_bm25",
            "reason": str(exc),
            "note": "tantivy 不可用，知识库检索降级为 FTS5 bigram BM25",
        }
    version = ""
    try:
        import importlib.metadata as _metadata

        version = _metadata.version("tantivy")
    except Exception:  # noqa: BLE001 - 版本读不到不影响可用性判定
        version = ""
    return {
        "engine": "tantivy",
        "available": True,
        "version": version,
        "mode": "tantivy_bm25",
        "note": "知识库词法检索权威 tantivy（中文 bigram + BM25）；"
                "FTS5 为降级面，会话检索同引擎按账号隔离",
    }


def _scope_dir(root: Path, scope_id: str) -> Path:
    digest = hashlib.sha256(
        f"v{SCHEMA_VERSION}:{scope_id}".encode("utf-8")).hexdigest()[:24]
    return root / digest


class ScopedFullTextIndex:
    """一个隔离域（Space / owner）的 tantivy 索引。

    文档形状：``{doc_id, group_id, scope_id, title, body}``——
    知识库 doc_id=chunk_id、group_id=document_id；会话
    doc_id=group_id=seq。``title`` 可空。body/title 原文进本
    模块后统一经 search_tokens 切词，调用方不预切。
    """

    def __init__(self, root: Path, scope_id: str) -> None:
        root_text = path_text_or_none(root)
        if root_text is None:
            raise ValueError("index root shape invalid")
        judged_scope = scope_id_or_none(scope_id)
        if judged_scope is None:
            raise ValueError("scope_id shape invalid")
        self._root = Path(root_text)
        self._scope_id = judged_scope
        self._dir = _scope_dir(self._root, self._scope_id)
        self._meta_path = self._dir / "jarvis-index-meta.json"

    @property
    def directory(self) -> Path:
        return self._dir

    # -- schema / open -------------------------------------------------
    def _schema(self, tantivy):
        builder = tantivy.SchemaBuilder()
        builder.add_text_field("doc_id", stored=True, tokenizer_name="raw")
        builder.add_text_field("group_id", stored=True, tokenizer_name="raw")
        builder.add_text_field("scope_id", stored=True, tokenizer_name="raw")
        builder.add_text_field("title", stored=False)
        builder.add_text_field("body", stored=False)
        return builder.build()

    def _open(self, tantivy, *, create: bool):
        if self._dir.is_symlink() or self._meta_path.is_symlink():
            # A planted symlink scope dir/meta must never be
            # written through to outside the index root.
            raise FullTextUnavailable("tantivy 索引目录形状无效")
        self._dir.mkdir(parents=True, exist_ok=True)
        schema = self._schema(tantivy)
        try:
            return tantivy.Index(schema, path=str(self._dir))
        except Exception:
            if not create:
                raise
            # 索引损坏/旧 schema：派生索引可弃，整目录重建。
            shutil.rmtree(self._dir, ignore_errors=True)
            self._dir.mkdir(parents=True, exist_ok=True)
            return tantivy.Index(schema, path=str(self._dir))

    def _read_meta(self) -> Dict[str, Any]:
        # Bounded strict read: duplicate keys (fingerprint flip),
        # NaN and huge meta files read as no meta, never trusted;
        # presentation is allowlist-judged (index_value).
        try:
            if self._meta_path.is_symlink() \
                    or self._meta_path.stat().st_size > 65536:
                return {}
            text = read_bounded_text(self._meta_path, 65536)
        except (OSError, ValueError):
            return {}
        from .atomic_value import strict_json_loads

        ok, data = strict_json_loads(text)
        if not ok:
            return {}
        return judged_index_meta(data, self._scope_id)

    def _write_meta(self, meta: Dict[str, Any]) -> None:
        self._dir.mkdir(parents=True, exist_ok=True)
        from .atomic_write import atomic_write_text

        atomic_write_text(
            self._meta_path, json.dumps(meta, ensure_ascii=False))

    @property
    def fingerprint(self) -> str:
        value = self._read_meta().get("fingerprint")
        return value if type(value) is str else ''

    @property
    def meta(self) -> Dict[str, Any]:
        return self._read_meta()

    # -- write ----------------------------------------------------------
    def _add(self, tantivy, writer, doc: Dict[str, str]) -> None:
        # doc already judged by index_value.validated_index_docs.
        # Empty title/body segment to "" by identity: calling
        # segment_text("") per doc pays a sidecar judgement IPC
        # per document (token_runs empty kind is uncached), which
        # made a 500k-doc conversation rebuild take >30min
        # (database-90ba6bd17436, run 53233939208 cancelled).
        # Non-empty text still goes through the sole authority.
        writer.add_document(tantivy.Document(
            doc_id=doc["doc_id"],
            group_id=doc["group_id"],
            scope_id=self._scope_id,
            title=segment_text(doc["title"]) if doc["title"] else "",
            body=segment_text(doc["body"]) if doc["body"] else "",
        ))

    @staticmethod
    def _judged_fingerprint(fingerprint: Any) -> str:
        judged = fingerprint_text_or_none(fingerprint)
        if judged is None:
            raise ValueError("fingerprint shape invalid")
        return judged

    def rebuild(self, docs: Iterable[Dict[str, Any]], fingerprint: str,
                meta_extra: Optional[Dict[str, Any]] = None) -> int:
        """整域重建：删旧索引目录后按账本行重写。返回文档数。"""
        judged_docs = validated_index_docs(docs)
        judged_fp = self._judged_fingerprint(fingerprint)
        judged_meta = meta_extra_or_empty(meta_extra)
        tantivy = _load_tantivy()
        with _lock:
            shutil.rmtree(self._dir, ignore_errors=True)
            index = self._open(tantivy, create=True)
            writer = index.writer()
            count = 0
            for doc in judged_docs:
                self._add(tantivy, writer, doc)
                count += 1
            writer.commit()
            writer.wait_merging_threads()
            self._write_meta({
                **judged_meta,
                "schema": SCHEMA_VERSION,
                "scope_id": self._scope_id,
                "fingerprint": judged_fp,
                "documents": count,
            })
            return count

    def upsert_group(
        self,
        group_id: str,
        docs: Sequence[Dict[str, Any]],
        fingerprint: str,
    ) -> None:
        """增量同步一组文档（先删组内旧行再写新行）。"""
        judged_group = identity_or_none(group_id, max_len=1024)
        if judged_group is None:
            raise ValueError("group_id shape invalid")
        judged_docs = validated_index_docs(docs)
        if any(doc["group_id"] != judged_group for doc in judged_docs):
            # A doc filed under another group would survive this
            # group's delete as a ghost hit.
            raise ValueError("group_id shape invalid")
        judged_fp = self._judged_fingerprint(fingerprint)
        tantivy = _load_tantivy()
        with _lock:
            index = self._open(tantivy, create=True)
            writer = index.writer()
            writer.delete_documents_by_term("group_id", judged_group)
            for doc in judged_docs:
                self._add(tantivy, writer, doc)
            writer.commit()
            writer.wait_merging_threads()
            meta = self._read_meta()
            meta.pop("documents", None)
            meta.update({
                "schema": SCHEMA_VERSION,
                "scope_id": self._scope_id,
                "fingerprint": judged_fp,
            })
            self._write_meta(meta)

    def delete_group(self, group_id: str, fingerprint: str) -> None:
        self.upsert_group(group_id, [], fingerprint)

    def add_documents(
        self, docs: Sequence[Dict[str, Any]], fingerprint: str,
        meta_extra: Optional[Dict[str, Any]] = None,
    ) -> None:
        """增量追加（会话新消息；doc_id 唯一，不做组删除）。"""
        judged_docs = validated_index_docs(docs)
        judged_fp = self._judged_fingerprint(fingerprint)
        judged_meta = meta_extra_or_empty(meta_extra)
        if not judged_docs:
            return
        tantivy = _load_tantivy()
        with _lock:
            index = self._open(tantivy, create=True)
            writer = index.writer()
            for doc in judged_docs:
                self._add(tantivy, writer, doc)
            writer.commit()
            writer.wait_merging_threads()
            meta = self._read_meta()
            meta.pop("documents", None)
            meta.update(judged_meta)
            meta.update({
                "schema": SCHEMA_VERSION,
                "scope_id": self._scope_id,
                "fingerprint": judged_fp,
            })
            self._write_meta(meta)

    # -- read -----------------------------------------------------------
    def search(
        self, query: str, *, limit: int,
        require_all_terms: bool = False,
        max_limit: int = 1000,
    ) -> Tuple[List[Tuple[str, float]], int]:
        """返回 ([(doc_id, score)] 按分降序, 总命中数)。

        查询词经 search_tokens 展开（中文 bigram/拉丁词），
        title/body 两字段 OR、title boost 3（同 FTS5 标题加权）。
        默认词间 OR（知识库召回排序口径）；``require_all_terms``
        时每词必须在 title/body 之一命中（词间 AND，会话搜索
        子串口径，同其 FTS5 降级面的 AND 短语——CI
        53233898245 shard13：OR 让「问题 7-3」命中全部 300 行
        含「问题」的 user 行，total 与小命中集契约相悖）。
        无可用查询词返回 ([], 0)；tantivy 不可用抛
        FullTextUnavailable 由调用方降级。
        """
        judged_limit = clamped_limit_or_none(limit)
        if judged_limit is None:
            raise ValueError("limit shape invalid")
        # Deep-offset session search (database-93dee95f89a3): the
        # 1000-hit clamp silently emptied indexed pages past
        # offset 1000 (total correct, count 0). Only a caller
        # that explicitly raises max_limit (session search,
        # bounded by its own fetched cap) widens the bound;
        # knowledge search keeps the 1000 default.
        if type(max_limit) is int and max_limit > 1000:
            judged_limit = max(1, min(max_limit, limit))
        judged_query = query_text_or_none(query)
        if judged_query is None:
            return [], 0
        terms = query_terms(judged_query)
        # 索引侧 segment_text 保留「7-3」整词，但 tantivy 默认
        # 分词入索引时按标点切成 7/3 两 token；查询词不做同口径
        # 再切分，term_query("7-3") 永远零命中（AND 口径下整查
        # 归零，OR 口径下被其它词掩盖）。按非字母数字边界切分、
        # 去重保序，与索引 token 对齐。
        split_terms: List[str] = []
        for term in terms:
            for part in re.split(r"[^0-9A-Za-z\u0080-\uffff]+", term):
                if part and part not in split_terms:
                    split_terms.append(part)
        terms = split_terms
        if not terms:
            return [], 0
        tantivy = _load_tantivy()
        with _lock:
            if not (self._dir / "meta.json").exists():
                return [], 0
            try:
                index = self._open(tantivy, create=False)
                index.reload()
                schema = index.schema
                subqueries = []
                for term in terms:
                    field_query = tantivy.Query.boolean_query([
                        (
                            tantivy.Occur.Should,
                            tantivy.Query.boost_query(
                                tantivy.Query.term_query(
                                    schema, "title", term),
                                3.0),
                        ),
                        (
                            tantivy.Occur.Should,
                            tantivy.Query.term_query(
                                schema, "body", term),
                        ),
                    ])
                    subqueries.append((
                        tantivy.Occur.Must
                        if require_all_terms
                        else tantivy.Occur.Should,
                        field_query,
                    ))
                parsed = tantivy.Query.boolean_query(subqueries)
                searcher = index.searcher()
                result = searcher.search(parsed, judged_limit)
                hits: List[Tuple[str, float]] = []
                seen = set()
                raw_hits = result.hits
                if type(raw_hits) not in (list, tuple):
                    raw_hits = []
                filtered = 0
                for score, address in list(raw_hits)[:judged_limit]:
                    doc = searcher.doc(address)
                    # 隔离域二次核对：无 scope/串域/残留行不进结果
                    # (index_value.fulltext_hit_or_none 唯一判定)。
                    judged = fulltext_hit_or_none(
                        doc.get_all("scope_id"), doc.get_all("doc_id"),
                        self._scope_id, score)
                    if judged is None or judged[0] in seen:
                        filtered += 1
                        continue
                    seen.add(judged[0])
                    hits.append(judged)
                hits.sort(key=lambda hit: -hit[1])
                count = result.count
                total = count if type(count) is int \
                    and 0 <= count <= 1_000_000 else len(hits)
                return hits, max(len(hits), total - filtered)
            except FullTextUnavailable:
                raise
            except Exception as exc:  # noqa: BLE001 - 索引损坏降级
                raise FullTextUnavailable(
                    f"tantivy 索引不可用（{type(exc).__name__}）"
                ) from exc


def fingerprint_of(parts: Sequence[Any]) -> str:
    """账本指纹：调用方给计数/最新时间/总长等单调量，本模块哈希。

    长度前缀类型编码（index_value 唯一权威）：分隔符碰撞
    （['a|b','c'] vs ['a','b|c']）不再冒充同一指纹留幽灵命中。
    """
    return hashlib.sha256(fingerprint_bytes(parts)).hexdigest()
