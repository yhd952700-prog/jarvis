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
"""

from __future__ import annotations

import hashlib
import json
import logging
import os
import shutil
import threading
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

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
            f"tantivy 未安装或不可用（{type(exc).__name__}: {exc}）"
        ) from exc
    return tantivy


def tantivy_status() -> Dict[str, Any]:
    """检索引擎状态（设置/状态面呈现；不可用如实标，不编造）。"""
    try:
        tantivy = _load_tantivy()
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
        self._root = Path(root)
        self._scope_id = str(scope_id or "")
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
        try:
            data = json.loads(self._meta_path.read_text(encoding="utf-8"))
            return data if isinstance(data, dict) else {}
        except (OSError, ValueError):
            return {}

    def _write_meta(self, meta: Dict[str, Any]) -> None:
        self._dir.mkdir(parents=True, exist_ok=True)
        tmp = self._meta_path.with_suffix(".tmp")
        tmp.write_text(json.dumps(meta, ensure_ascii=False), encoding="utf-8")
        os.replace(tmp, self._meta_path)

    @property
    def fingerprint(self) -> str:
        return str(self._read_meta().get("fingerprint") or "")

    @property
    def meta(self) -> Dict[str, Any]:
        return self._read_meta()

    # -- write ----------------------------------------------------------
    def _add(self, tantivy, writer, doc: Dict[str, Any]) -> None:
        writer.add_document(tantivy.Document(
            doc_id=str(doc["doc_id"]),
            group_id=str(doc.get("group_id") or doc["doc_id"]),
            scope_id=self._scope_id,
            title=segment_text(str(doc.get("title") or "")),
            body=segment_text(str(doc.get("body") or "")),
        ))

    def rebuild(self, docs: Iterable[Dict[str, Any]], fingerprint: str,
                meta_extra: Optional[Dict[str, Any]] = None) -> int:
        """整域重建：删旧索引目录后按账本行重写。返回文档数。"""
        tantivy = _load_tantivy()
        with _lock:
            shutil.rmtree(self._dir, ignore_errors=True)
            index = self._open(tantivy, create=True)
            writer = index.writer()
            count = 0
            for doc in docs:
                self._add(tantivy, writer, doc)
                count += 1
            writer.commit()
            writer.wait_merging_threads()
            self._write_meta({
                "schema": SCHEMA_VERSION,
                "scope_id": self._scope_id,
                "fingerprint": fingerprint,
                "documents": count,
                **(meta_extra or {}),
            })
            return count

    def upsert_group(
        self,
        group_id: str,
        docs: Sequence[Dict[str, Any]],
        fingerprint: str,
    ) -> None:
        """增量同步一组文档（先删组内旧行再写新行）。"""
        tantivy = _load_tantivy()
        with _lock:
            index = self._open(tantivy, create=True)
            writer = index.writer()
            writer.delete_documents_by_term("group_id", str(group_id))
            for doc in docs:
                self._add(tantivy, writer, doc)
            writer.commit()
            writer.wait_merging_threads()
            meta = self._read_meta()
            meta.update({
                "schema": SCHEMA_VERSION,
                "scope_id": self._scope_id,
                "fingerprint": fingerprint,
            })
            self._write_meta(meta)

    def delete_group(self, group_id: str, fingerprint: str) -> None:
        self.upsert_group(group_id, [], fingerprint)

    def add_documents(
        self, docs: Sequence[Dict[str, Any]], fingerprint: str,
        meta_extra: Optional[Dict[str, Any]] = None,
    ) -> None:
        """增量追加（会话新消息；doc_id 唯一，不做组删除）。"""
        if not docs:
            return
        tantivy = _load_tantivy()
        with _lock:
            index = self._open(tantivy, create=True)
            writer = index.writer()
            for doc in docs:
                self._add(tantivy, writer, doc)
            writer.commit()
            writer.wait_merging_threads()
            meta = self._read_meta()
            meta.update({
                "schema": SCHEMA_VERSION,
                "scope_id": self._scope_id,
                "fingerprint": fingerprint,
                **(meta_extra or {}),
            })
            self._write_meta(meta)

    # -- read -----------------------------------------------------------
    def search(
        self, query: str, *, limit: int
    ) -> Tuple[List[Tuple[str, float]], int]:
        """返回 ([(doc_id, score)] 按分降序, 总命中数)。

        查询词经 search_tokens 展开（中文 bigram/拉丁词），
        title/body 两字段 OR、title boost 3（同 FTS5 标题加权）。
        无可用查询词返回 ([], 0)；tantivy 不可用抛
        FullTextUnavailable 由调用方降级。
        """
        terms = query_terms(query)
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
                    subqueries.append((
                        tantivy.Occur.Should,
                        tantivy.Query.boost_query(
                            tantivy.Query.term_query(schema, "title", term),
                            3.0),
                    ))
                    subqueries.append((
                        tantivy.Occur.Should,
                        tantivy.Query.term_query(schema, "body", term),
                    ))
                parsed = tantivy.Query.boolean_query(subqueries)
                searcher = index.searcher()
                result = searcher.search(parsed, max(1, int(limit)))
                hits: List[Tuple[str, float]] = []
                for score, address in result.hits:
                    doc = searcher.doc(address)
                    # 隔离域二次核对：索引目录串域/残留行不进结果。
                    scopes = doc.get_all("scope_id") or []
                    if scopes and str(scopes[0]) != self._scope_id:
                        continue
                    doc_ids = doc.get_all("doc_id") or []
                    if doc_ids:
                        hits.append((str(doc_ids[0]), float(score)))
                return hits, int(result.count)
            except FullTextUnavailable:
                raise
            except Exception as exc:  # noqa: BLE001 - 索引损坏降级
                raise FullTextUnavailable(
                    f"tantivy 索引不可用（{type(exc).__name__}: {exc}）"
                ) from exc


def fingerprint_of(parts: Sequence[Any]) -> str:
    """账本指纹：调用方给计数/最新时间/总长等单调量，本模块哈希。"""
    raw = "|".join(str(part) for part in parts)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()
