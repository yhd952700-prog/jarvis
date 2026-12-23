"""真实工作测试场：用测试数据跑只读闭环，禁真实外发。

规则（后端强制，不靠前端自觉）：
* 操作白名单只有只读：google-drive 的 list_files / read_file，
  以及任意已连接应用的 status 健康查看。写/发/删/分享/付款类
  操作一律 refused 并记审计，方法体不执行。
* 员工分配：带 bot_id 时先过连接中心 visible_bots fail-closed
  校验，员工永远拿不到 token（token 只在服务端取用）。
* 未连接 / 员工未分配 / 凭据失效 = blocked，如实返回原因，
  不冒充成功、不编数据。
* 每次运行落 test_field_runs（与连接中心同库，重启保留）+
  connection_audit 审计行；可选建一条 [测试场] 团队任务并
  回填 task_id（Task/Run/Audit 三件齐）。
* 结果只回摘要（计数/类型分布/文本长度与短摘录），不回 token、
  不回完整文件正文。
"""
from __future__ import annotations

import json
import sqlite3
import time
import uuid
from collections import Counter
from typing import Any, Callable, Dict, Optional

READONLY_OPS = {
    "google-drive": ("list_files", "read_file", "status"),
}
_GENERIC_READONLY = ("status",)
_WRITE_HINTS = ("send", "write", "create", "delete", "share", "update",
                "post", "pay", "upload", "move", "rename")

_SCHEMA = """
CREATE TABLE IF NOT EXISTS test_field_runs (
  run_id TEXT PRIMARY KEY,
  service_id TEXT NOT NULL, bot_id TEXT NOT NULL DEFAULT '',
  space_id TEXT NOT NULL DEFAULT '', operation TEXT NOT NULL,
  status TEXT NOT NULL, detail TEXT NOT NULL DEFAULT '',
  summary TEXT NOT NULL DEFAULT '{}', task_id TEXT NOT NULL DEFAULT '',
  created_at REAL NOT NULL
);
"""


class TestFieldRefused(PermissionError):
    """测试场拒绝非只读操作（禁真实外发）。"""


def _runs_conn(center: Any) -> sqlite3.Connection:
    path = getattr(center, "path", None) or ":memory:"
    conn = sqlite3.connect(path, timeout=5.0)
    conn.row_factory = sqlite3.Row
    conn.executescript(_SCHEMA)
    return conn


def list_runs(center: Any, limit: int = 20) -> list:
    with _runs_conn(center) as c:
        rows = c.execute(
            "SELECT * FROM test_field_runs ORDER BY created_at DESC LIMIT ?",
            (max(1, min(int(limit or 20), 100)),)).fetchall()
    out = []
    for r in rows:
        d = dict(r)
        try:
            d["summary"] = json.loads(d.get("summary") or "{}")
        except ValueError:
            d["summary"] = {}
        out.append(d)
    return out


def _record(center, run: Dict[str, Any]) -> Dict[str, Any]:
    with _runs_conn(center) as c:
        c.execute(
            "INSERT INTO test_field_runs(run_id,service_id,bot_id,space_id,"
            "operation,status,detail,summary,task_id,created_at) "
            "VALUES(?,?,?,?,?,?,?,?,?,?)",
            (run["run_id"], run["service_id"], run["bot_id"],
             run["space_id"], run["operation"], run["status"],
             run["detail"], json.dumps(run["summary"], ensure_ascii=False),
             run.get("task_id") or "", run["created_at"]))
    try:
        center.record_audit(run["service_id"], f"test_field_{run['status']}",
                            actor=run["bot_id"] or "owner",
                            detail=f"run={run['run_id']} op={run['operation']}")
    except Exception:
        pass
    return run


def run_test_field(center: Any, *, service_id: str, operation: str,
                   bot_id: str = "", space_id: Optional[str] = None,
                   query: str = "", file_id: str = "",
                   drive_client_factory: Optional[Callable[[str], Any]] = None,
                   team_store: Any = None,
                   actor: str = "owner") -> Dict[str, Any]:
    """跑一次测试场只读闭环。返回 run 记录（status: completed|blocked|refused）。"""
    service_id = (service_id or "").strip()
    operation = (operation or "").strip()
    run: Dict[str, Any] = {
        "run_id": f"tf-{uuid.uuid4().hex[:12]}",
        "service_id": service_id, "bot_id": bot_id or "",
        "space_id": space_id or "", "operation": operation,
        "status": "blocked", "detail": "", "summary": {},
        "task_id": "", "created_at": time.time(),
        "external_send": False,
    }
    allowed = READONLY_OPS.get(service_id, _GENERIC_READONLY)
    if operation not in allowed:
        run["status"] = "refused"
        run["detail"] = (
            f"测试场只允许只读操作 {list(allowed)}；「{operation}」"
            + ("属写/外发类，硬拒不执行。" if any(
                h in operation for h in _WRITE_HINTS) else "不在白名单，硬拒不执行。"))
        return _record(center, run)

    entry = None
    try:
        entry = (center.get(service_id, space_id=space_id)
                 if space_id is not None else center.get(service_id))
    except Exception:
        entry = None
    if not entry or entry.get("status") != "connected":
        run["detail"] = (
            f"应用 {service_id} 未连接（状态 "
            f"{(entry or {}).get('status') or 'not_connected'}），"
            "测试场如实阻塞：先完成官方授权连接，再跑只读测试。")
        run["summary"] = {"connected": False}
        return _record(center, run)

    if bot_id:
        try:
            center.assert_bot_can_use(service_id, bot_id, space_id=space_id)
        except Exception as exc:
            run["detail"] = f"员工未分配该应用（fail-closed）：{exc}"
            run["summary"] = {"connected": True, "allocated": False}
            return _record(center, run)

    # Task（可选注入；失败不阻断只读运行，但如实标注）
    if team_store is not None:
        try:
            task = team_store.create_task(
                f"[测试场] {service_id} {operation} 只读验证", actor)
            run["task_id"] = str(task.get("task_id") or "")
        except Exception as exc:  # noqa: BLE001
            run["summary"]["task_error"] = str(exc)[:200]

    try:
        if operation == "status":
            run["summary"].update({
                "connected": True,
                "scopes": entry.get("scopes") or [],
                "visible_bots": entry.get("visible_bots") or [],
                "last_used": entry.get("last_used"),
            })
            run["status"] = "completed"
            run["detail"] = "连接状态只读查看完成，未调用外部写接口。"
        elif service_id == "google-drive":
            token = (center.valid_access_token_for_bot(

                service_id, bot_id, space_id=space_id,

                actor=actor)

                if bot_id else center.valid_access_token(

                service_id, actor=actor, space_id=space_id))
            if drive_client_factory is not None:
                client = drive_client_factory(token)
            else:
                from .google_drive import DriveClient
                client = DriveClient(token)
            if operation == "list_files":
                files = client.list_files(query=query, page_size=20)
                kinds = Counter(f["mime_type"] or "未知" for f in files)
                run["summary"].update({
                    "file_count": len(files),
                    "mime_types": dict(kinds),
                    "total_size": sum(f["size"] or 0 for f in files),
                    "names": [f["name"] for f in files[:10]],
                })
                run["detail"] = (
                    f"Drive 只读列出 {len(files)} 个文件并完成类型/大小分析；"
                    "未写、未分享、未外发。")
            else:  # read_file
                if not file_id:
                    run["detail"] = "read_file 需指定 file_id（先跑 list_files 拿 id）。"
                    return _record(center, run)
                doc = client.read_text(file_id)
                text = doc.get("text") or ""
                run["summary"].update({
                    "name": doc.get("name"), "mime_type": doc.get("mime_type"),
                    "chars": doc.get("chars"), "lines": text.count("\n") + 1,
                    "truncated": bool(doc.get("truncated")),
                    "excerpt": text[:500],
                })
                run["detail"] = "Drive 只读读取文本并完成长度/行数分析；正文不落审计。"
            run["status"] = "completed"
    except Exception as exc:  # noqa: BLE001 - 上游/凭据失败如实 blocked
        run["status"] = "blocked"
        run["detail"] = f"只读调用未完成（如实阻塞，不编结果）：{exc}"[:500]
    finally:
        if team_store is not None and run.get("task_id"):
            try:
                team_store.update_task_status(
                    run["task_id"],
                    "done" if run["status"] == "completed" else "failed")
            except Exception:
                pass
    return _record(center, run)


def run_account_test_field(svc: Any, *, account_id: str,
                           operation: str, bot_id: str = "",
                           query: str = "", file_id: str = "",
                           drive_client_factory: Optional[Callable] = None,
                           team_store: Any = None,
                           actor: str = "owner",
                           principal: Optional[str] = None,
                           is_root: bool = False) -> Dict[str, Any]:
    """账号面测试场（B28 缺口处置，旧 test-field 等价）。

    同一白名单/禁外发/落记录口径；连接状态与员工分配走多账号
    三级授权（tool grant），不再依赖旧单条目 visible_bots。
    运行记录与旧面同表（center 同库），runs 列表一处看全。
    """
    center = svc.center
    account = svc.get_account(account_id, owner_principal=principal,
                              is_root=is_root)
    service_id = str((account or {}).get("service_id") or "")
    operation = (operation or "").strip()
    run: Dict[str, Any] = {
        "run_id": f"tf-{uuid.uuid4().hex[:12]}",
        "service_id": service_id, "bot_id": bot_id or "",
        "space_id": str((account or {}).get("space_id") or ""),
        "operation": operation, "status": "blocked", "detail": "",
        "summary": {"account_id": account_id}, "task_id": "",
        "created_at": time.time(), "external_send": False,
    }
    allowed = READONLY_OPS.get(service_id, _GENERIC_READONLY)
    if operation not in allowed:
        run["status"] = "refused"
        run["detail"] = (
            f"测试场只允许只读操作 {list(allowed)}；「{operation}」"
            + ("属写/外发类，硬拒不执行。" if any(
                h in operation for h in _WRITE_HINTS)
               else "不在白名单，硬拒不执行。"))
        return _record(center, run)
    if not account or account.get("status") != "connected":
        run["detail"] = (
            f"账号未连接（状态 "
            f"{(account or {}).get('status') or 'not_found'}），"
            "测试场如实阻塞：先完成官方授权连接，再跑只读测试。")
        run["summary"]["connected"] = False
        return _record(center, run)
    if bot_id:
        decision = svc.authorize(
            account_id, agent_id=bot_id, tool_id="*",
            operation="read", space_id=account.get("space_id"),
            principal=principal, is_root=is_root, actor=actor)
        if not decision.get("allowed"):
            run["detail"] = (
                "员工未分配该账号（fail-closed）："
                f"{decision.get('reason') or decision.get('level')}")
            run["summary"].update({"connected": True,
                                   "allocated": False})
            return _record(center, run)
    if team_store is not None:
        try:
            task = team_store.create_task(
                f"[测试场] {service_id} {operation} 只读验证", actor)
            run["task_id"] = str(task.get("task_id") or "")
        except Exception as exc:  # noqa: BLE001
            run["summary"]["task_error"] = str(exc)[:200]
    try:
        if operation == "status":
            run["summary"].update({
                "connected": True,
                "scopes": account.get("scopes") or [],
                "visible_bots": sorted({
                    g["agent_id"] for g in svc.tool_grants(account_id)
                    if g.get("tool_id") == "*"
                    and g.get("policy") != "deny"}),
                "last_used": account.get("last_used_at"),
            })
            run["status"] = "completed"
            run["detail"] = "连接状态只读查看完成，未调用外部写接口。"
        elif service_id == "google-drive":
            if bot_id:
                token = svc.credential_for_tool(
                    account_id, agent_id=bot_id, tool_id="*",
                    operation="read",
                    space_id=account.get("space_id"),
                    principal=principal, is_root=is_root)
            else:
                raw = svc.vault.get(account["credential_ref"]) \
                    if account.get("credential_ref") else None
                try:
                    doc = json.loads(raw or "{}")
                except ValueError:
                    doc = {}
                token = str(doc.get("access_token") or raw or "")
            if not token:
                raise RuntimeError("凭据不可读")
            client = drive_client_factory(token) \
                if drive_client_factory is not None else None
            if client is None:
                from .google_drive import DriveClient
                client = DriveClient(token)
            if operation == "list_files":
                files = client.list_files(query=query, page_size=20)
                kinds = Counter(f["mime_type"] or "未知" for f in files)
                run["summary"].update({
                    "file_count": len(files),
                    "mime_types": dict(kinds),
                    "total_size": sum(f["size"] or 0 for f in files),
                    "names": [f["name"] for f in files[:10]],
                })
                run["detail"] = (
                    f"Drive 只读列出 {len(files)} 个文件并完成类型/大小"
                    "分析；未写、未分享、未外发。")
            else:  # read_file
                if not file_id:
                    run["detail"] = "read_file 需指定 file_id（先跑 list_files 拿 id）。"
                    return _record(center, run)
                doc = client.read_text(file_id)
                text = doc.get("text") or ""
                run["summary"].update({
                    "name": doc.get("name"),
                    "mime_type": doc.get("mime_type"),
                    "chars": doc.get("chars"),
                    "lines": text.count("\n") + 1,
                    "truncated": bool(doc.get("truncated")),
                    "excerpt": text[:500],
                })
                run["detail"] = "Drive 只读读取文本并完成长度/行数分析；正文不落审计。"
            run["status"] = "completed"
    except Exception as exc:  # noqa: BLE001
        run["status"] = "blocked"
        run["detail"] = f"只读调用未完成（如实阻塞，不编结果）：{exc}"[:500]
    finally:
        if team_store is not None and run.get("task_id"):
            try:
                team_store.update_task_status(
                    run["task_id"],
                    "done" if run["status"] == "completed" else "failed")
            except Exception:
                pass
    return _record(center, run)
