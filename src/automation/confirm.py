"""确认票据：SQLite 持久化、单次消费、TTL ≤ 30s、绑定主体 + 会话 + 步号 + 指纹。

不复用现有 grant 体系。票据的原子消费依赖一条 ``UPDATE ... WHERE status='pending'
AND expires_at > now`` 语句，并要求 ``rowcount == 1``；并发消费时只有一方成功。
"""

from __future__ import annotations

import os
import secrets
import sqlite3
import threading
import time
from typing import Callable

from src.common.action_value import MAX_REF, action_label_or_none
from src.common.clock_value import wall_reading_or_none
from src.common.confirm_value import db_path_or_none, expiry_ok
from src.common.automation_value import fingerprint_or_none, identity_or_none, kind_or_unknown, preview_or_none, step_or_none
from src.common.ttl_value import clamped_ttl
from src.common.hash_chain import sha256_text as _sha256
from src.common.principal_names import normalize_principal
from src.common.sqlite_connection import connect_sqlite
from src.common.sqlite_store import SqliteCloseMixin
from src.common.transaction_value import rollback_quietly

from .contracts import (
    MAX_CONFIRMATION_TTL_SECONDS,
    AutomationError,
    ConfirmationTicket,
    TicketConsumeResult,
)

_QUEUE_SCHEMA = """
CREATE TABLE IF NOT EXISTS automation_confirmation_tickets (
    ticket_id TEXT PRIMARY KEY,
    principal TEXT NOT NULL,
    session_id TEXT NOT NULL,
    step_no INTEGER NOT NULL,
    action_fingerprint TEXT NOT NULL,
    preview TEXT NOT NULL,
    status TEXT NOT NULL,
    created_at REAL NOT NULL,
    expires_at REAL NOT NULL,
    consumed_at REAL
);
CREATE INDEX IF NOT EXISTS idx_automation_tickets_status
    ON automation_confirmation_tickets(status, expires_at);
"""

_PREVIEW_LIMIT = 200


class SqliteConfirmationBroker(SqliteCloseMixin):
    """确认票据的 SQLite 实现。

    ``ticket_id`` 存的是票据令牌的 sha256：原始令牌只返回给调用方，不落库，
    即使数据库被读取也无法重放。``clock`` 可注入，便于确定性测试过期。
    """

    def __init__(
        self,
        db_path: str,
        *,
        clock: Callable[[], float] = time.time,
        max_ttl: float = MAX_CONFIRMATION_TTL_SECONDS,
    ) -> None:
        judged_path = db_path_or_none(db_path)
        if judged_path is None:
            raise AutomationError("invalid_db_path")
        db_path = judged_path
        self._db_path = db_path
        self._clock = clock
        self._max_ttl = clamped_ttl(
            max_ttl, default=MAX_CONFIRMATION_TTL_SECONDS,
            low=1.0, high=MAX_CONFIRMATION_TTL_SECONDS)
        self._lock = threading.RLock()
        os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)
        self._conn = connect_sqlite(
            str(db_path), timeout=30.0, check_same_thread=False
        )
        self._conn.row_factory = sqlite3.Row
        with self._conn:
            self._conn.executescript(_QUEUE_SCHEMA)

    # ---------------------------------------------------------------- 签发
    def issue(
        self,
        *,
        principal: str,
        principal_kind: str,
        session_id: str,
        step_no: int,
        action_fingerprint: str,
        preview: str,
        ttl_seconds: float = MAX_CONFIRMATION_TTL_SECONDS,
    ) -> ConfirmationTicket:
        kind = kind_or_unknown(principal_kind)
        if kind != "human":
            # 服务身份永远不能确认任何动作。
            raise AutomationError("service_identity", "只有人类主体可以签发确认票据")
        principal = identity_or_none(normalize_principal(principal))
        if not principal:
            raise AutomationError("principal_missing")
        session_id = identity_or_none(session_id)
        if not session_id:
            raise AutomationError("session_missing")
        action_fingerprint = fingerprint_or_none(action_fingerprint)
        if not action_fingerprint:
            raise AutomationError("fingerprint_missing")
        step = step_or_none(step_no)
        if step is None:
            raise AutomationError("invalid_step_no")
        preview_text = preview_or_none(preview, _PREVIEW_LIMIT)
        if preview_text is None:
            raise AutomationError("invalid_preview")

        # Invalid ttl gets a short safe window, never the longest:
        # max(1, min(max, nan)) used to return max (duration-sweep).
        ttl = clamped_ttl(
            ttl_seconds, default=min(10.0, self._max_ttl),
            low=1.0, high=self._max_ttl)
        now = wall_reading_or_none(self._clock)
        if now is None:
            raise AutomationError("clock_invalid")
        # ci732626: a minted token can read secret-shaped to
        # ConfirmationTicket's label judgement (e.g. the
        # "00<38+ chars>" vendor-token pattern matches ~1/4096
        # token_urlsafe(32) values), so issue() intermittently
        # raised invalid_confirmation_ticket_shape on its own
        # token -- same disease sessions.py already re-mints
        # for session ids. Re-mint until the producer's own
        # token passes the contract judgement; the DB row is
        # only written for the accepted token.
        token = secrets.token_urlsafe(32)
        for _ in range(16):
            if action_label_or_none(token, MAX_REF) == token:
                break
            token = secrets.token_urlsafe(32)
        if action_label_or_none(token, MAX_REF) != token:
            raise AutomationError("ticket_mint_failed")
        ticket_id = _sha256(token)

        with self._lock, self._conn:
            self._conn.execute(
                "INSERT INTO automation_confirmation_tickets "
                "(ticket_id, principal, session_id, step_no, action_fingerprint, "
                " preview, status, created_at, expires_at, consumed_at) "
                "VALUES (?, ?, ?, ?, ?, ?, 'pending', ?, ?, NULL)",
                (
                    ticket_id,
                    principal,
                    session_id,
                    step,
                    action_fingerprint,
                    preview_text,
                    now,
                    now + ttl,
                ),
            )

        return ConfirmationTicket(
            ticket=token,
            principal=principal,
            session_id=session_id,
            step_no=step,
            action_fingerprint=action_fingerprint,
            preview=preview_text,
            expires_at=now + ttl,
        )

    # ---------------------------------------------------------------- 消费
    def consume(
        self,
        *,
        ticket: str,
        principal: str,
        session_id: str,
        step_no: int,
        action_fingerprint: str,
    ) -> TicketConsumeResult:
        ticket = identity_or_none(ticket)
        session_id = identity_or_none(session_id)
        action_fingerprint = fingerprint_or_none(action_fingerprint)
        step = step_or_none(step_no)
        if not ticket or not session_id or not action_fingerprint \
                or step is None:
            return TicketConsumeResult(ok=False, reason="binding_mismatch")
        ticket_id = _sha256(ticket)
        principal = identity_or_none(normalize_principal(principal))
        if not principal:
            return TicketConsumeResult(ok=False, reason="binding_mismatch")
        now = wall_reading_or_none(self._clock)
        if now is None:
            return TicketConsumeResult(ok=False, reason="clock_invalid")

        with self._lock:
            try:
                self._conn.execute("BEGIN IMMEDIATE")
                row = self._conn.execute(
                    "SELECT * FROM automation_confirmation_tickets WHERE ticket_id=?",
                    (ticket_id,),
                ).fetchone()
                if row is None:
                    self._conn.rollback()
                    return TicketConsumeResult(ok=False, reason="not_found")

                if (
                    normalize_principal(row["principal"]) != principal
                    or row["session_id"] != session_id
                    or row["step_no"] != step
                    or row["action_fingerprint"] != action_fingerprint
                ):
                    self._conn.rollback()
                    return TicketConsumeResult(ok=False, reason="binding_mismatch")

                if not expiry_ok(row["created_at"], row["expires_at"],
                                 now, MAX_CONFIRMATION_TTL_SECONDS):
                    self._conn.rollback()
                    return TicketConsumeResult(ok=False, reason="expired")
                if row["status"] != "pending":
                    self._conn.rollback()
                    return TicketConsumeResult(ok=False, reason="already_consumed")

                cursor = self._conn.execute(
                    "UPDATE automation_confirmation_tickets "
                    "SET status='consumed', consumed_at=? "
                    "WHERE ticket_id=? AND principal=? AND session_id=? AND step_no=? "
                    "AND action_fingerprint=? AND status='pending' AND expires_at > ?",
                    (
                        now,
                        ticket_id,
                        # 存量行可能是旧拼写, UPDATE 按行内原值匹配
                        row["principal"],
                        session_id,
                        step,
                        action_fingerprint,
                        now,
                    ),
                )
                if cursor.rowcount != 1:
                    self._conn.rollback()
                    from src.common.expiry import epoch_expired

                    reason = "expired" if epoch_expired(
                        row["expires_at"], now=now) else "consume_failed"
                    return TicketConsumeResult(ok=False, reason=reason)

                self._conn.commit()
            except BaseException:
                # transaction-check: KeyboardInterrupt/SystemExit must
                # not leave the long-lived connection in a transaction.
                rollback_quietly(self._conn)
                raise

        return TicketConsumeResult(
            ok=True,
            ticket=ConfirmationTicket(
                ticket=ticket,
                principal=principal,
                session_id=session_id,
                step_no=step,
                action_fingerprint=action_fingerprint,
                preview=preview_or_none(row["preview"],
                                        _PREVIEW_LIMIT) or "",
                expires_at=(row["expires_at"]
                            if isinstance(row["expires_at"],
                                          (int, float))
                            and not isinstance(row["expires_at"], bool)
                            else now),
            ),
        )
