"""写端点 Idempotency-Key 落库（S-P0-4 / BUG-1）。

覆盖端点：POST /v1/companies、POST /v1/workbench/bots、
POST /v1/company-spaces/{space_id}/records（首批）；sup-idempotency
扩展批见 idempotent_response 调用点（Space/成员/任务墙、Bot 草稿/
分组/群聊、子任务、goals/assign/delegate、employees、connect-apps、
model-hub、connect-apps connect、files upload、审批建卡/决定、
日程建单、记账/确认入账、biz 合同登记/供应商报价/社媒草稿/
歌单/曲目、life 旅行/旅行项/学习卡/关怀人、support 工单/反馈、
org 节点/任职、workflow 定义/副本/导入）。
密钥类载荷（api_key/token/password 等）进指纹前先经
redact_secret_fields 只留 sha256，幂等库永不落明文密钥。

语义（写死，勿漂移）：
- 键作用域 = (principal, Idempotency-Key)，DB 主键唯一；同一键跨
  端点复用也算复用。请求指纹 = sha256(method + path + 规范化
  JSON body)；同键同指纹 = 重放，返回首次落库的结果（状态码 +
  body 原样），绝不二次执行；同键异指纹 = 409
  idempotency_key_reuse。
- 并发同键：先 claim（status=in_progress）后执行，后到者 409
  idempotency_in_progress，不产生第二份。执行抛错则删 claim，
  客户端可用同键重试。进程在执行后、结果落库前崩溃留下的
  in_progress 超过 STALE_SECONDS 可被同键同指纹接管重执行
  （跨库无法原子，此窗口靠业务侧同名/校验兜底，见下）。
- 无键：行为与旧版一致（除公司同名规则），不落幂等表。
- 同名语义：公司名在同一 owner 内规范化（strip+casefold）唯一，
  重复建/改名 409 company_name_exists 并回既有 company_id
  （存量已重复的行不建 DB 唯一索引以免迁移失败，应用层锁内查，
  最早一行为准）；员工名、records 内容同名/同文合法，只靠
  Idempotency-Key 去重，不做名称唯一。

迁移/回滚：独立库 idempotency.db（JARVIS_IDEMPOTENCY_DB 覆盖，
否则 JARVIS_DATA_DIR 下，再否则 data/）。既有 DB 文件缺表时，
建表前先备份为 <db>.bak-pre-idempotency-<ts>。回滚 = 停服后
恢复该备份，或直接 DROP TABLE idempotency_keys（业务表与已建
公司/员工/records 不受影响，仅失去重放记忆）。
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import sqlite3
import threading
import time
from pathlib import Path
from typing import Any, Callable, Dict, Optional, Tuple

from src.common.sqlite_connection import connect_sqlite
from ..common.principal_names import normalize_principal

STALE_SECONDS = 600.0
MAX_KEY_LENGTH = 200

_SCHEMA = """
CREATE TABLE IF NOT EXISTS idempotency_keys(
 principal TEXT NOT NULL, idem_key TEXT NOT NULL,
 fingerprint TEXT NOT NULL, endpoint TEXT NOT NULL,
 status TEXT NOT NULL, response_status INTEGER,
 response_body TEXT, created_at REAL NOT NULL, completed_at REAL,
 PRIMARY KEY(principal, idem_key));
"""


class IdempotencyConflict(Exception):
    """409：同键异指纹（reuse）或同键执行中（in_progress）。"""

    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


def _plain_body(value: Any) -> Any:
    """Exact-container/scalar copy for fingerprinting: subclass
    hooks (evil list/dict/str) never run; exotic values fingerprint
    by type name only, never repr/str."""
    if type(value) is dict:
        return {(k if type(k) is str else type(k).__name__):
                _plain_body(v) for k, v in value.items()}
    if type(value) in (list, tuple):
        return [_plain_body(v) for v in value]
    if type(value) in (str, int, float, bool) or value is None:
        return value
    return {"__type__": type(value).__name__}


def request_fingerprint(method: str, path: str, body: Any) -> str:
    canonical = json.dumps(_plain_body(body), sort_keys=True,
                           ensure_ascii=False, separators=(",", ":"))
    method = method if type(method) is str else ""
    path = path if type(path) is str else ""
    return hashlib.sha256(
        f"{method.upper()}\n{path}\n{canonical}".encode("utf-8")
    ).hexdigest()


def _default_db_path() -> str:
    try:
        from ..common.data_paths import resolve_store_path
        return resolve_store_path(
            "idempotency.db",
            Path(__file__).resolve().parents[2] / "data" / "idempotency.db",
            env_var="JARVIS_IDEMPOTENCY_DB")
    except Exception:
        explicit = os.environ.get("JARVIS_IDEMPOTENCY_DB")
        if explicit:
            return explicit
        return str(Path(__file__).resolve().parents[2] / "data"
                   / "idempotency.db")


class IdempotencyStore:
    def __init__(self, db_path: str | Path):
        self.db_path = str(db_path)
        self._lock = threading.Lock()
        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        existed = os.path.isfile(self.db_path)
        self._conn = connect_sqlite(str(self.db_path), check_same_thread=False, timeout=5.0)
        self._conn.row_factory = sqlite3.Row
        self._conn.execute("PRAGMA busy_timeout=5000")
        with self._lock:
            has_table = self._conn.execute(
                "SELECT 1 FROM sqlite_master WHERE type='table' "
                "AND name='idempotency_keys'").fetchone()
            if existed and not has_table:
                # 迁移前备份：既有库文件先留一份可回滚副本再建表。
                backup = (f"{self.db_path}.bak-pre-idempotency-"
                          f"{int(time.time())}")
                self._conn.commit()
                shutil.copyfile(self.db_path, backup)
            self._conn.executescript(_SCHEMA)
            self._conn.commit()

    def close(self):
        # close-check: garbage/None conn crashed; clear ref first.
        from ..common.close_value import close_quietly
        conn, self._conn = getattr(self, "_conn", None), None
        close_quietly(conn)

    def _row(self, principal: str, key: str):
        return self._conn.execute(
            "SELECT * FROM idempotency_keys WHERE principal=? AND idem_key=?",
            (principal, key)).fetchone()

    def execute(self, principal: str, key: Optional[str], fingerprint: str,
                endpoint: str, status_code: int,
                fn: Callable[[], Dict[str, Any]]
                ) -> Tuple[int, Dict[str, Any], bool]:
        """执行 fn 或重放既有结果。返回 (status, body, replayed)。"""
        # 作用域主体归一: human:alice 与 alice 同一作用域, 同键换
        # 拼写不得双执行 (principal 扫查第二批)。
        principal = normalize_principal(principal)
        key = (key or "").strip()
        if not key:
            result = fn()
            if (isinstance(result, tuple) and len(result) == 2
                    and isinstance(result[0], int)
                    and isinstance(result[1], dict)):
                return result[0], result[1], False
            return status_code, result, False
        if len(key) > MAX_KEY_LENGTH:
            raise ValueError("Idempotency-Key too long")
        now = time.time()
        claimed = False
        for _attempt in range(3):
            with self._lock:
                try:
                    self._conn.execute(
                        "INSERT INTO idempotency_keys "
                        "VALUES(?,?,?,?,?,NULL,NULL,?,NULL)",
                        (principal, key, fingerprint, endpoint,
                         "in_progress", now))
                    self._conn.commit()
                    claimed = True
                except sqlite3.IntegrityError:
                    self._conn.rollback()
                if claimed:
                    break
                row = self._row(principal, key)
                if row is None:
                    continue  # 并发删 claim 后重新 claim
                if row["fingerprint"] != fingerprint:
                    raise IdempotencyConflict(
                        "idempotency_key_reuse",
                        "Idempotency-Key 已用于不同请求")
                if row["status"] == "completed":
                    return (int(row["response_status"]),
                            json.loads(row["response_body"]), True)
                if now - float(row["created_at"]) <= STALE_SECONDS:
                    raise IdempotencyConflict(
                        "idempotency_in_progress",
                        "相同 Idempotency-Key 的请求正在执行")
                # stale in_progress 接管：CAS 抢占，抢不到按执行中处理。
                cur = self._conn.execute(
                    "UPDATE idempotency_keys SET created_at=? "
                    "WHERE principal=? AND idem_key=? "
                    "AND status='in_progress' AND created_at=?",
                    (now, principal, key, row["created_at"]))
                self._conn.commit()
                if cur.rowcount != 1:
                    raise IdempotencyConflict(
                        "idempotency_in_progress",
                        "相同 Idempotency-Key 的请求正在执行")
                claimed = True
                break
        if not claimed:
            raise IdempotencyConflict(
                "idempotency_in_progress",
                "相同 Idempotency-Key 的请求正在执行")
        try:
            result = fn()
            # fn 可回 (status, body) 表达动态状态码（如 batch 201/200），
            # 回放时原样恢复该状态码；只回 dict 时用入参 status_code。
            if (isinstance(result, tuple) and len(result) == 2
                    and isinstance(result[0], int)
                    and isinstance(result[1], dict)):
                status_code, body = result
            else:
                body = result
        except BaseException:
            with self._lock:
                self._conn.execute(
                    "DELETE FROM idempotency_keys WHERE principal=? "
                    "AND idem_key=? AND status='in_progress'",
                    (principal, key))
                self._conn.commit()
            raise
        with self._lock:
            self._conn.execute(
                "UPDATE idempotency_keys SET status='completed', "
                "response_status=?, response_body=?, completed_at=? "
                "WHERE principal=? AND idem_key=?",
                (status_code,
                 json.dumps(body, ensure_ascii=False, default=str),
                 time.time(), principal, key))
            self._conn.commit()
        return status_code, body, False


_store: Optional[IdempotencyStore] = None
_store_path: Optional[str] = None
_store_lock = threading.Lock()


def get_idempotency_store() -> IdempotencyStore:
    """单例按解析路径缓存：数据目录/env 变化（测试隔离）自动重开，
    绝不把上一套数据的键带进下一套。"""
    global _store, _store_path
    path = _default_db_path()
    with _store_lock:
        if _store is None or _store_path != path:
            if _store is not None:
                try:
                    _store.close()
                except Exception:
                    pass
            _store = IdempotencyStore(path)
            _store_path = path
        return _store


def _reset_idempotency_store():
    global _store, _store_path
    with _store_lock:
        if _store is not None:
            try:
                _store.close()
            except Exception:
                pass
        _store = None
        _store_path = None


def run_idempotent(principal: str, key: Optional[str], method: str,
                   path: str, body: Any, status_code: int,
                   fn: Callable[[], Dict[str, Any]]
                   ) -> Tuple[int, Dict[str, Any], bool]:
    """端点入口：无键直通 fn，有键走落库 claim/重放。"""
    if not (key or "").strip():
        result = fn()
        if (isinstance(result, tuple) and len(result) == 2
                and isinstance(result[0], int)
                and isinstance(result[1], dict)):
            return result[0], result[1], False
        return status_code, result, False
    fingerprint = request_fingerprint(method, path, body)
    return get_idempotency_store().execute(
        principal, key, fingerprint, f"{method.upper()} {path}",
        status_code, fn)


_SECRET_FIELDS = frozenset({
    "api_key", "apikey", "token", "bot_token", "signing_secret",
    "app_password", "password", "secret", "access_token",
    "refresh_token", "client_secret", "authorization",
})


def redact_secret_fields(body: Any) -> Any:
    """指纹用载荷副本：密钥字段只留 sha256（异密钥仍异指纹 409），
    明文永不进指纹计算之外的任何落库。非 dict 原样返回。"""
    if type(body) is dict:
        out = {}
        for k, v in body.items():
            present = v is not None and v is not False and not (
                type(v) in (str, list, dict, tuple, bytes)
                and len(v) == 0) and not (
                type(v) in (int, float) and v == 0)
            if type(k) is str and k.lower() in _SECRET_FIELDS and present:
                plain = v if type(v) is str else json.dumps(
                    _plain_body(v), sort_keys=True, ensure_ascii=False)
                out[k] = {"sha256": hashlib.sha256(
                    plain.encode("utf-8")).hexdigest()}
            elif type(v) in (dict, list):
                out[k] = redact_secret_fields(v)
            else:
                out[k] = v
        return out
    if type(body) is list:
        return [redact_secret_fields(v) for v in body]
    return body


def idempotent_response(principal: str, key: Optional[str], method: str,
                        path: str, body: Any, status_code: int,
                        fn: Callable[[], Any]):
    """HTTP 端点统一入口：冲突 409（code 同首批）、键过长 422、
    回放带 Idempotency-Replayed: true；无键与旧行为一致。
    载荷自动脱敏密钥字段后再算指纹。

    响应形状：无键且实际状态 200 时直返 payload（dict），与端点
    ``-> Dict[str, Any]`` 注解及幂等包装前的直调契约一致，FastAPI
    序列化出的 HTTP 状态/正文不变；有键（需回放头）或非 200
    （状态码由包装定，如 201）仍返 JSONResponse。"""
    from fastapi import HTTPException
    from fastapi.responses import JSONResponse

    # 直调端点函数时 FastAPI Header 默认值未解析（Header 对象），按无键处理
    if not isinstance(key, str):
        key = None
    if key and len(key.strip()) > MAX_KEY_LENGTH:
        raise HTTPException(status_code=422,
                            detail="Idempotency-Key too long")
    try:
        status, payload, replayed = run_idempotent(
            principal, key, method, path, redact_secret_fields(body),
            status_code, fn)
    except IdempotencyConflict as e:
        raise HTTPException(
            status_code=409,
            detail={"code": e.code, "message": e.message}) from e
    if not (key or "").strip() and status == 200 and not replayed:
        return payload
    return JSONResponse(
        status_code=status, content=payload,
        headers={"Idempotency-Replayed": "true"} if replayed else None)
