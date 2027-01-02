#!/usr/bin/env python3
"""Owner approval register enforcement (Hughes 2027-01-02 order).

12 fixed-number items. Structured SQLite store with append-only audit
events; pre-execution check blocks restricted actions unless the item
status is approved (已批准/附条件批准). Ordinary work not matching a
restricted pattern is allowed. Stdlib only.
"""
import argparse
import json
import os
import re
import sqlite3
import sys
import threading
import time

STATUSES = ("尚未到审批阶段", "等待证据", "等待主人决定", "已批准",
            "附条件批准", "已拒绝", "已完成")
APPROVED = ("已批准", "附条件批准")

# id, name, initial status, precondition, evidence, risk, fee, decision
ITEMS = [
    (1, "恢复分支合并正式 main", "等待证据", "CI 全绿",
     "最终SHA/完整CI记录/QG审查/合并差异影响/回滚方案",
     "正式主干变更", "否", "未决定"),
    (2, "正式后端切换", "等待证据", "彩排完成、CI全绿及最终证据",
     "彩排报告/网关调度数据库验证/真数据读写/Space隔离/回滚方案",
     "正式服务切换", "否", "未决定"),
    (3, "正式包及 Release", "尚未到审批阶段", "满分验收",
     "构建/SBOM/签名/安装/升级/回滚/安全验证",
     "对外正式发布", "可能", "未决定"),
    (4, "Windows 真机验收", "尚未到审批阶段", "满分阶段",
     "真机环境与验收用例就绪记录", "验收结论决定交付", "否", "未决定"),
    (5, "外部账号和 Key 连接", "尚未到审批阶段", "逐个安全授权流程",
     "服务清单/最小权限范围", "账号密钥安全", "视服务", "未决定"),
    (6, "TUF 更新密钥", "尚未到审批阶段", "签名通道落地、生成时通知保管",
     "可信生成记录/Key ID/公钥指纹/离线恢复轮换说明",
     "私钥不得入Git/日志/Drive明文/聊天", "否",
     "保管方式已批准(2027-01-01);密钥未生成"),
    (7, "正式证书 CA", "尚未到审批阶段", "零成本优先,付费须另批",
     "docs/CERTIFICATE-ZERO-COST-20270102.md",
     "费用与身份资料", "否(付费另批)", "零成本评估已批准;付费未批准"),
    (8, "生产主机和基础设施选择", "尚未到审批阶段", "架构/资源/价格评估完成",
     "OpenSandbox/S3/NATS/Kafka/Prometheus评估报告",
     "付费生产资源", "可能", "未决定"),
    (9, "质量门切换", "已拒绝", "仅独立评估对照",
     "对照测试结果(如重提)", "正式门禁变更", "否", "先不替换"),
    (10, "Alertmanager 告警目的地", "等待主人决定",
     "Telegram先按第5项安全连接授权",
     "告警分级方案P0/P1即时/P2汇总/普通进日报",
     "打扰与漏报", "否", "推荐Telegram待确认"),
    (11, "五页工作台宿主切换", "已拒绝", "预览修复核对、主人检查预览",
     "预览核对记录", "定版工作台替换", "否", "暂不切换"),
    (12, "额外技能和 SDK", "尚未到审批阶段", "分别审计评估不批量",
     "pm-skills72审计/Kotlin-Swift待计划/CodeQL核对",
     "批量膨胀与门禁变更", "否(付费另批)", "分别处理"),
]

# Restricted action patterns per item (execution, not preparation).
RESTRICTED = {
    1: r"merge.{0,20}(to\s+)?main|合并.{0,10}(正式\s*)?main|push.{0,20}main",
    2: r"backend\s+switch|production\s+switch|正式后端切换|生产(后端)?切换|切换正式(服务|后端|网关)",
    3: r"formal\s+release|publish\s+release|正式发布|发布\s*Release|创建\s*Release",
    4: r"windows\s+real[- ]machine\s+acceptance|真机验收(提交|执行)",
    5: r"connect\s+(feishu|github|discord|slack|telegram|langfuse).{0,20}(token|key|account)|连接.{0,10}(飞书|账号|Key|Token)",
    6: r"enable\s+tuf\s+signing|启用.{0,10}TUF.{0,10}签名|生成\s*TUF.{0,6}密钥",
    7: r"buy.{0,20}(certificate|ca\b)|购买.{0,10}(证书|CA)|提交身份资料",
    8: r"deploy\s+production|purchase.{0,20}(host|server|s3|kafka|nats)|开通.{0,10}生产|部署付费生产",
    9: r"switch.{0,20}(ty|oxlint|rolldown).{0,20}gate|切换.{0,10}(质量门|正式门禁)",
    10: r"enable\s+alertmanager.{0,20}telegram|启用.{0,10}告警(发送|目的地)",
    11: r"switch.{0,20}(five-page|workbench)\s+host|切换.{0,10}(五页|工作台).{0,6}宿主",
    12: r"bulk\s+install.{0,20}(pm-skills|sdk)|批量安装.{0,10}(技能|SDK)|install\s+(kotlin|swift)\s+sdk|安装\s*(Kotlin|Swift)\s*SDK",
}

SCHEMA = """
CREATE TABLE IF NOT EXISTS approvals(
 id INTEGER PRIMARY KEY, name TEXT NOT NULL, status TEXT NOT NULL,
 precondition TEXT, evidence TEXT, risk TEXT, fee TEXT,
 decision TEXT, decision_at TEXT, execution_record TEXT,
 updated_at REAL NOT NULL);
CREATE TABLE IF NOT EXISTS approval_events(
 seq INTEGER PRIMARY KEY AUTOINCREMENT, ts REAL NOT NULL,
 item_id INTEGER NOT NULL, kind TEXT NOT NULL, from_status TEXT,
 to_status TEXT, basis TEXT, evidence TEXT, actor TEXT, detail TEXT);
CREATE TRIGGER IF NOT EXISTS approval_events_no_update
 BEFORE UPDATE ON approval_events
 BEGIN SELECT RAISE(ABORT,'approval_events append-only'); END;
CREATE TRIGGER IF NOT EXISTS approval_events_no_delete
 BEFORE DELETE ON approval_events
 BEGIN SELECT RAISE(ABORT,'approval_events append-only'); END;
"""

DEFAULT_DB = os.path.join(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))), ".jarvis-autonomous", "approvals.db")


def connect(db_path=None):
    path = db_path or DEFAULT_DB
    os.makedirs(os.path.dirname(path), exist_ok=True)
    conn = sqlite3.connect(path, timeout=30, isolation_level=None,
                           check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=DELETE")
    conn.execute("PRAGMA busy_timeout=30000")
    conn.execute("PRAGMA mmap_size=0")
    conn.executescript(SCHEMA)
    return conn


def _event(conn, item_id, kind, frm, to, basis, evidence, actor, detail=""):
    conn.execute(
        "INSERT INTO approval_events(ts,item_id,kind,from_status,to_status,"
        "basis,evidence,actor,detail) VALUES (?,?,?,?,?,?,?,?,?)",
        (time.time(), item_id, kind, frm, to, basis, evidence, actor, detail))


def init(conn, actor="system"):
    """Seed 12 items once; never overwrite existing decisions/history."""
    added = 0
    for item in ITEMS:
        cur = conn.execute(
            "INSERT OR IGNORE INTO approvals(id,name,status,precondition,"
            "evidence,risk,fee,decision,decision_at,execution_record,"
            "updated_at) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
            (*item, "2027-01-02" if item[0] in (6, 7, 9, 10, 11, 12)
             else None, None, time.time()))
        if cur.rowcount:
            added += 1
            _event(conn, item[0], "init", None, item[2],
                   "Hughes 2027-01-02 approval register order",
                   "JARVIS-OWNER-APPROVAL-REGISTER.md", actor)
    return added


def list_items(conn):
    init(conn)
    return [dict(r) for r in conn.execute(
        "SELECT * FROM approvals ORDER BY id")]


def transition(conn, item_id, to_status, basis, evidence, actor,
               decision=None):
    if to_status not in STATUSES:
        raise ValueError(f"invalid status {to_status!r}")
    if not basis or not evidence or not actor:
        raise ValueError("basis, evidence and actor are required")
    init(conn)
    row = conn.execute("SELECT * FROM approvals WHERE id=?",
                       (item_id,)).fetchone()
    if row is None:
        raise ValueError(f"unknown item {item_id}")
    conn.execute("BEGIN IMMEDIATE")
    try:
        conn.execute(
            "UPDATE approvals SET status=?, decision=COALESCE(?,decision),"
            " decision_at=?, updated_at=? WHERE id=?",
            (to_status, decision, time.strftime("%Y-%m-%dT%H:%M:%S%z"),
             time.time(), item_id))
        _event(conn, item_id, "transition", row["status"], to_status,
               basis, evidence, actor, decision or "")
        conn.execute("COMMIT")
    except Exception:
        conn.execute("ROLLBACK")
        raise
    return dict(conn.execute("SELECT * FROM approvals WHERE id=?",
                             (item_id,)).fetchone())


def match_items(text):
    return [i for i, pat in RESTRICTED.items()
            if re.search(pat, text or "", re.IGNORECASE)]


LOCK = threading.Lock()


def check(conn, text="", item_id=None):
    """Pre-execution gate. Returns dict; allowed=False blocks."""
    with LOCK:
        return _check_locked(conn, text, item_id)


def _check_locked(conn, text="", item_id=None):
    init(conn)
    ids = [item_id] if item_id else match_items(text)
    if not ids:
        return {"allowed": True, "items": [],
                "reason": "ordinary work, no restricted approval item"}
    blocked = []
    for i in ids:
        row = conn.execute("SELECT * FROM approvals WHERE id=?",
                           (i,)).fetchone()
        if row is None:
            blocked.append({"id": i, "status": "unknown"})
        elif row["status"] not in APPROVED:
            blocked.append({"id": i, "name": row["name"],
                            "status": row["status"]})
    deps = {7: [5, 6, 3, 4], 10: [5], 3: [4, 6, 7]}
    if blocked:
        for b in blocked:
            _event(conn, b["id"], "blocked", b["status"], b["status"],
                   "pre-execution approval check", text[:200], "gate")
        return {"allowed": False, "items": blocked,
                "depends_on": {str(i): deps.get(i, []) for i in ids},
                "reason": "owner approval not granted for restricted item"}
    return {"allowed": True, "items": ids,
            "reason": "approved status on register"}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default=None)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("init")
    sub.add_parser("list")
    c = sub.add_parser("check")
    c.add_argument("--item", type=int, default=None)
    c.add_argument("text", nargs="*", default=[])
    t = sub.add_parser("transition")
    t.add_argument("item", type=int)
    t.add_argument("status")
    t.add_argument("--basis", required=True)
    t.add_argument("--evidence", required=True)
    t.add_argument("--actor", required=True)
    t.add_argument("--decision", default=None)
    a = ap.parse_args(argv)
    conn = connect(a.db)
    if a.cmd == "init":
        print(json.dumps({"added": init(conn),
                          "items": list_items(conn)}, ensure_ascii=False))
    elif a.cmd == "list":
        print(json.dumps(list_items(conn), ensure_ascii=False, indent=1))
    elif a.cmd == "check":
        result = check(conn, " ".join(a.text), a.item)
        print(json.dumps(result, ensure_ascii=False))
        return 0 if result["allowed"] else 2
    elif a.cmd == "transition":
        print(json.dumps(transition(conn, a.item, a.status, a.basis,
                                     a.evidence, a.actor, a.decision),
                         ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
