"""后端新建议 C 五面单权威：整包验证、插件套件、Webhook 投递、
邮件附件/日历冲突、浏览器会话隔离。

成熟核心（已声明依赖）：zipfile/hashlib（整包）、jsonschema 经
skill_manifest（插件清单）、tenacity（唯一重试权威）、httpx（投递）、
Playwright context（浏览器隔离）。审批边界不变：对外投递/发送仍走
既有审批，本模块只做投递可靠性与状态，不绕过审批。
"""
from __future__ import annotations

import hashlib
import hmac
import io
import json
import sqlite3
import time
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

# ---------------------------------------------------------------- 整包验证
def verify_export_archive(data: bytes) -> Dict[str, Any]:
    """导入前验证整包：格式、成员路径安全、逐成员 sha256（清单有则核）。"""
    problems: List[str] = []
    try:
        archive = zipfile.ZipFile(io.BytesIO(data))
    except zipfile.BadZipFile:
        return {"ok": False, "problems": ["不是有效的 ZIP 整包"], "members": 0}
    names = archive.namelist()
    for name in names:
        if name.startswith("/") or ".." in Path(name).parts:
            problems.append(f"成员路径不安全：{name}")
    manifest: Dict[str, Any] = {}
    if "manifest.json" not in names:
        problems.append("缺 manifest.json")
    else:
        try:
            manifest = json.loads(archive.read("manifest.json"))
        except Exception:
            problems.append("manifest.json 不是有效 JSON")
    if manifest and not str(manifest.get("format") or "").startswith("jarvis."):
        problems.append("manifest format 不是 JARVIS 整包格式")
    checksums = manifest.get("member_sha256") or {}
    verified = 0
    for name, expected in checksums.items():
        if name not in names:
            problems.append(f"清单成员缺失：{name}")
            continue
        actual = hashlib.sha256(archive.read(name)).hexdigest()
        if not hmac.compare_digest(actual, str(expected)):
            problems.append(f"成员校验和不符：{name}")
        else:
            verified += 1
    return {"ok": not problems, "problems": problems,
            "members": len(names), "verified_members": verified,
            "format": manifest.get("format"),
            "import_supported": sorted((manifest.get("import_supported") or {}).keys())}


def member_checksums(members: Dict[str, bytes]) -> Dict[str, str]:
    return {name: hashlib.sha256(content).hexdigest()
            for name, content in sorted(members.items())}

# ---------------------------------------------------------------- 插件套件
def plugin_scaffold(name: str) -> Dict[str, Any]:
    """插件开发套件脚手架：清单模板（权限声明走 skill_manifest 词表）。"""
    slug = "".join(c if c.isalnum() or c in "-_" else "-" for c in name.strip().lower())
    return {"name": slug or "my-plugin", "version": "0.1.0",
            "description": "", "entry": "main.py",
            "permissions": {"actions": [], "files": [], "accounts": [], "network": []},
            "tests": ["tests/test_plugin.py"]}


def plugin_validate(package: Dict[str, Any]) -> Dict[str, Any]:
    """套件校验：结构 + 权限清单规范化 + 入口/测试文件声明齐全。"""
    from .skill_manifest import SkillManifestError, normalize_permission_manifest
    problems: List[str] = []
    for field in ("name", "version", "entry"):
        if not str(package.get(field) or "").strip():
            problems.append(f"缺 {field}")
    manifest = None
    try:
        manifest = normalize_permission_manifest(package.get("permissions"))
    except SkillManifestError as exc:
        problems.append(str(exc))
    if not package.get("tests"):
        problems.append("缺 tests 声明（套件要求带测试）")
    return {"ok": not problems, "problems": problems,
            "permission_manifest": manifest,
            "requires_approval": (manifest or {}).get("requires_approval", [])}

# ---------------------------------------------------------------- Webhook 投递
class WebhookDeliveryStore:
    """出站 Webhook 可靠投递：签名、tenacity 重试、死信、重放。

    单账本 sqlite；secret 只用于 HMAC 签名不落盘明文（存哈希指纹）。
    投递动作本身的审批由调用方既有审批链决定，本店不绕过。
    """

    def __init__(self, path: Path) -> None:
        self._path = Path(path)
        self._path.parent.mkdir(parents=True, exist_ok=True)
        with self._db() as db:
            db.execute(
                "CREATE TABLE IF NOT EXISTS webhook_deliveries ("
                "id INTEGER PRIMARY KEY, url TEXT, payload TEXT, "
                "status TEXT, attempts INTEGER, last_error TEXT, "
                "created_at TEXT, space_id TEXT)")

    def _db(self) -> sqlite3.Connection:
        return sqlite3.connect(self._path)

    @staticmethod
    def sign(secret: str, payload: bytes) -> str:
        return "sha256=" + hmac.new(
            secret.encode(), payload, hashlib.sha256).hexdigest()

    def enqueue(self, url: str, payload: Dict[str, Any], *,
                space_id: str = "") -> int:
        with self._db() as db:
            cur = db.execute(
                "INSERT INTO webhook_deliveries"
                "(url,payload,status,attempts,last_error,created_at,space_id)"
                " VALUES (?,?, 'pending',0,'',?,?)",
                (url, json.dumps(payload, ensure_ascii=False),
                 datetime.now(timezone.utc).isoformat(), space_id))
            return int(cur.lastrowid)

    def deliver(self, delivery_id: int, *, secret: str = "",
                sender: Optional[Callable[..., Any]] = None,
                max_attempts: int = 3) -> Dict[str, Any]:
        from tenacity import Retrying, stop_after_attempt, wait_none
        with self._db() as db:
            row = db.execute(
                "SELECT url,payload FROM webhook_deliveries WHERE id=?",
                (delivery_id,)).fetchone()
        if row is None:
            return {"ok": False, "status": "not_found"}
        url, payload_text = row
        body = payload_text.encode()
        headers = {"Content-Type": "application/json",
                   "X-Jarvis-Delivery": str(delivery_id)}
        if secret:
            headers["X-Jarvis-Signature"] = self.sign(secret, body)
        send = sender or self._httpx_send
        attempts = 0
        try:
            for attempt in Retrying(stop=stop_after_attempt(max_attempts),
                                    wait=wait_none(), reraise=True):
                with attempt:
                    attempts += 1
                    response = send(url, content=body, headers=headers)
                    status = int(getattr(response, "status_code", 200))
                    if status >= 400:
                        raise RuntimeError(f"HTTP {status}")
        except Exception as exc:  # noqa: BLE001 - 死信如实记录
            self._mark(delivery_id, "dead", attempts, str(exc)[:200])
            return {"ok": False, "status": "dead", "attempts": attempts,
                    "error": str(exc)[:200]}
        self._mark(delivery_id, "delivered", attempts, "")
        return {"ok": True, "status": "delivered", "attempts": attempts}

    @staticmethod
    def _httpx_send(url: str, *, content: bytes, headers: Dict[str, str]) -> Any:
        import httpx
        return httpx.post(url, content=content, headers=headers, timeout=10.0)

    def _mark(self, delivery_id: int, status: str, attempts: int,
              error: str) -> None:
        with self._db() as db:
            db.execute(
                "UPDATE webhook_deliveries SET status=?,attempts=?,"
                "last_error=? WHERE id=?",
                (status, attempts, error, delivery_id))

    def replay(self, delivery_id: int, **kwargs: Any) -> Dict[str, Any]:
        """死信重放：重置为 pending 后再投递。"""
        with self._db() as db:
            db.execute(
                "UPDATE webhook_deliveries SET status='pending' WHERE id=?",
                (delivery_id,))
        return self.deliver(delivery_id, **kwargs)

    def counts(self, *, space_id: Optional[str] = None) -> Dict[str, int]:
        sql = ("SELECT status,COUNT(*) FROM webhook_deliveries")
        args: tuple = ()
        if space_id is not None:
            sql += " WHERE space_id=?"
            args = (space_id,)
        with self._db() as db:
            rows = db.execute(sql + " GROUP BY status", args).fetchall()
        out = {"pending": 0, "delivered": 0, "dead": 0}
        for status, count in rows:
            out[str(status)] = int(count)
        return out

# ---------------------------------------------------------------- 邮件/日历
def email_attachment_meta(message: Dict[str, Any]) -> List[Dict[str, Any]]:
    """邮件附件元数据入箱（只元数据不下载正文，下载走审批）。"""
    out = []
    for att in message.get("attachments") or []:
        if isinstance(att, dict) and att.get("filename"):
            out.append({"filename": str(att["filename"])[:200],
                        "mime": str(att.get("mime") or att.get("mimeType") or ""),
                        "size": int(att.get("size") or 0)})
    return out


def calendar_conflicts(events: List[Any], start: datetime,
                       end: Optional[datetime]) -> List[Dict[str, Any]]:
    """日程冲突判定：与既有事件时间重叠即冲突（同账号面由调用方过滤）。"""
    new_end = end or start
    out = []
    for event in events:
        ev_start = getattr(event, "start", None)
        ev_end = getattr(event, "end", None) or ev_start
        if ev_start is None:
            continue
        if start < ev_end and ev_start < new_end:
            out.append({"id": getattr(event, "id", ""),
                        "title": getattr(event, "title", ""),
                        "start": ev_start.isoformat(),
                        "end": ev_end.isoformat()})
    return out

# ---------------------------------------------------------------- 浏览器隔离
def browser_isolation_key(*, space_id: str, agent_id: str) -> str:
    """每 Space 每员工独立浏览器会话键（登录态/下载目录隔离）。"""
    raw = f"{space_id or 'default'}:{agent_id or 'default'}"
    return hashlib.sha256(raw.encode()).hexdigest()[:16]


def browser_profile_dirs(base: Path, *, space_id: str,
                         agent_id: str) -> Dict[str, Path]:
    key = browser_isolation_key(space_id=space_id, agent_id=agent_id)
    root = Path(base) / "browser-profiles" / key
    return {"profile": root / "profile", "downloads": root / "downloads",
            "storage_state": root / "storage-state.json"}


def status_counts(store: Optional[WebhookDeliveryStore] = None) -> Dict[str, Any]:
    """前端状态计数（只计数不摊路径/载荷）。"""
    counts = store.counts() if store is not None else {
        "pending": 0, "delivered": 0, "dead": 0}
    return {"webhook_deliveries": counts,
            "surfaces": ["bundle_verify", "plugin_devkit",
                         "webhook_delivery", "mail_calendar",
                         "browser_isolation"]}

from fastapi import APIRouter
router = APIRouter(prefix="/v1/be-suggest-c", tags=["be-suggest-c"])

@router.get("/status")
def be_suggest_c_status() -> Dict[str, Any]:
    return status_counts()
