"""Google Drive 只读客户端（连接应用闭环第一条）。

只走官方 Drive API v3，只读：列文件 / 搜文件 / 取元数据 / 读文本
（Google 文档导出 text/plain、纯文本类直接下载）。本模块没有任何
写方法（不建、不改、不删、不分享），scope 亦只申请 drive.readonly；
员工分配与撤销由连接中心 visible_bots / revoke 强制，token 只在
服务端内存流转，永不返回给员工或前端。
没接通（连接中心 google-drive 未连接）抛 NotConfiguredError，
不返回假文件。
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional

DRIVE_BASE = "https://www.googleapis.com/drive/v3"
READONLY_SCOPE = "https://www.googleapis.com/auth/drive.readonly"
_FILE_FIELDS = "files(id,name,mimeType,size,modifiedTime,owners(displayName))"
_TEXT_MIMES = ("text/", "application/json", "application/xml")


class DriveNotConfiguredError(RuntimeError):
    """Google Drive 还没接通：连接中心无有效 google-drive 连接。"""


def _client(transport: Any = None):
    import httpx

    kwargs: Dict[str, Any] = {"timeout": 20.0}
    if transport is not None:
        kwargs["transport"] = transport
    return httpx.Client(**kwargs)


class DriveClient:
    """Drive API v3 最小只读客户端；transport 供测试注入假上游。"""

    def __init__(self, token: str, transport: Any = None) -> None:
        if not (token or "").strip():
            raise DriveNotConfiguredError(
                "Google Drive 还没接通：请先在连接应用里完成 Google Drive "
                "官方授权（只读），再读取文件。")
        self._token = token.strip()
        self._transport = transport

    def _headers(self) -> Dict[str, str]:
        return {"Authorization": f"Bearer {self._token}"}

    def list_files(self, query: str = "", page_size: int = 20) -> List[Dict[str, Any]]:
        """列/搜文件（只读元数据）。query 为 Drive 搜索语法，如 name contains 'x'。"""
        params: Dict[str, Any] = {
            "pageSize": max(1, min(int(page_size or 20), 100)),
            "fields": _FILE_FIELDS,
            "orderBy": "modifiedTime desc",
            "trashed": "false",
        }
        if query:
            params["q"] = query
        with _client(self._transport) as client:
            resp = client.get(f"{DRIVE_BASE}/files",
                              headers=self._headers(), params=params)
        resp.raise_for_status()
        out = []
        for f in resp.json().get("files") or []:
            out.append({
                "id": str(f.get("id") or ""),
                "name": str(f.get("name") or ""),
                "mime_type": str(f.get("mimeType") or ""),
                "size": int(f["size"]) if str(f.get("size") or "").isdigit() else None,
                "modified_time": str(f.get("modifiedTime") or ""),
            })
        return out

    def get_file(self, file_id: str) -> Dict[str, Any]:
        with _client(self._transport) as client:
            resp = client.get(
                f"{DRIVE_BASE}/files/{file_id}", headers=self._headers(),
                params={"fields": "id,name,mimeType,size,modifiedTime"})
        resp.raise_for_status()
        f = resp.json()
        return {
            "id": str(f.get("id") or file_id),
            "name": str(f.get("name") or ""),
            "mime_type": str(f.get("mimeType") or ""),
            "size": int(f["size"]) if str(f.get("size") or "").isdigit() else None,
            "modified_time": str(f.get("modifiedTime") or ""),
        }

    def read_text(self, file_id: str, *, max_chars: int = 200_000) -> Dict[str, Any]:
        """读文本内容（上限截断并明示）。非文本类如实拒绝，不编内容。"""
        meta = self.get_file(file_id)
        mime = meta["mime_type"]
        with _client(self._transport) as client:
            if mime.startswith("application/vnd.google-apps."):
                resp = client.get(f"{DRIVE_BASE}/files/{file_id}/export",
                                  headers=self._headers(),
                                  params={"mimeType": "text/plain"})
            elif mime.startswith(_TEXT_MIMES):
                resp = client.get(f"{DRIVE_BASE}/files/{file_id}",
                                  headers=self._headers(),
                                  params={"alt": "media"})
            else:
                raise ValueError(
                    f"文件「{meta['name']}」类型 {mime or '未知'} 不是可读文本，"
                    "测试场只读文本/ Google 文档，不做格式猜测。")
        resp.raise_for_status()
        text = resp.text or ""
        return {**meta, "text": text[:max_chars],
                "truncated": len(text) > max_chars,
                "chars": min(len(text), max_chars)}


def drive_status(center: Any = None, space_id: Any = None) -> Dict[str, Any]:
    """Drive 接通状态（只认连接中心 google-drive，撤销即断开）。"""
    entry = None
    if center is not None:
        try:
            entry = (center.get("google-drive", space_id=space_id)
                     if space_id is not None else center.get("google-drive"))
        except Exception:
            entry = None
    connected = bool(entry and entry.get("status") == "connected")
    return {
        "service_id": "google-drive",
        "connected": connected,
        "status": (entry or {}).get("status") or "not_connected",
        "scopes": (entry or {}).get("scopes") or [],
        "readonly": READONLY_SCOPE in ((entry or {}).get("scopes") or []),
        "visible_bots": (entry or {}).get("visible_bots") or [],
        "missing": [] if connected else [
            "JARVIS_GOOGLE_OAUTH_CLIENT_ID",
            "JARVIS_GOOGLE_OAUTH_CLIENT_SECRET",
            "Google 测试账号 OAuth 授权（drive.readonly）",
        ],
    }
