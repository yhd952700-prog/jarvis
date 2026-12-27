"""影子 principal 存量迁移: 把影子拼写行迁到规范名 (2026-12-26).

背景: 入口/查找归一 (``src/common/principal_names.normalize_principal``)
落地前, ``" human:alice"`` 经入口 strip 后以字面 ``"human:alice"``
落库, 与规范 ``"alice"`` 并存成影子账号: membership 按规范名查不到
影子行, 身份索引只认其一. 本模块是存量数据迁移工具, 覆盖三面:

* 身份库 (JSON / SQLite 两后端): ``human_identities.principal`` 与
  账号树 ``principal`` / ``parent_id`` / ``root_id`` 引用;
* company_space 库: ``companies.owner``、
  ``space_memberships.principal_id``、``file_space_map.owner``;
* legacy spaces 库: ``spaces.owner``、``space_members.principal``、
  ``space_tasks.assignee`` (当前指派; ``created_by`` 是历史归属不改,
  审计 actor 同理不改).

安全口径 (fail-closed, 宁可不迁不可误迁):

* 默认 dry-run 只报计划; ``apply=True`` 才写, 写前对每个有变更的
  文件做备份 (``<path>.pre-shadow-migrate-<ts>.bak``).
* 规范名为空或 ``role:`` 保留名: 绝不迁 (不给保留名洗白), 报冲突.
* 身份行带 HMAC 完整性标签且标签覆盖 principal: 改名前先验旧标签,
  验过才改名并重签; 无钥匙带标签 / 有钥匙无标签 / 标签验不过一律
  跳过 -- 绝不给未认证行补签 (那等于把攻击者可写行认证成真).
  无钥匙且无标签的行改名后仍无标签, 加载时照旧被拒, 无增益.
* 身份规范行与影子行并存 (或多影子同规范名): 冲突跳过, 人工合并
  (权限/激活码/恢复码哈希合并语义不自动裁决).
* membership 并存合并: 同一主体, 取最高角色 + 最早加入时间,
  其余行删除并计数 (加成员的管理员本意即授该主体).
* ``file_space_map`` 规范行已存在: 影子行冲突保留不删 (映射清单
  可能不同, 不丢数据).
* 缺失的库文件不创建; 表不存在按零行处理. 幂等: 重跑除冲突外
  零计划.
"""
from __future__ import annotations

import json
import os
import shutil
import sqlite3
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

from src.common.principal_names import (
    is_reserved_role_principal, normalize_principal)
from src.company_space.roles import SPACE_ROLES
from src.kernels.identity import _persistence as P

_ROLE_RANK = {role: len(SPACE_ROLES) - i for i, role in enumerate(SPACE_ROLES)}


def _new_report() -> Dict[str, Any]:
    return {"scanned": 0, "planned": 0, "renamed": 0, "merged": 0,
            "actions": [], "conflicts": [], "backup": None}


def _classify(raw: Any) -> Tuple[Optional[str], Optional[str]]:
    """(规范名, 冲突原因); 非影子拼写返回 (None, None)."""
    if not isinstance(raw, str) or not raw:
        return None, None
    canonical = normalize_principal(raw)
    if canonical == raw:
        return None, None
    if not canonical:
        return canonical, "empty_canonical"
    if is_reserved_role_principal(canonical):
        return canonical, "reserved_role"
    return canonical, None


def _backup_path(path: str) -> str:
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")
    dest = f"{path}.pre-shadow-migrate-{stamp}.bak"
    counter = 1
    while os.path.exists(dest):
        counter += 1
        dest = f"{path}.pre-shadow-migrate-{stamp}-{counter}.bak"
    return dest


def _backup_sqlite(path: str) -> str:
    dest = _backup_path(path)
    src = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    try:
        dst = sqlite3.connect(dest)
        try:
            src.backup(dst)
        finally:
            dst.close()
    finally:
        src.close()
    return dest


def _backup_file(path: str) -> str:
    dest = _backup_path(path)
    shutil.copy2(path, dest)
    return dest


def _tables(conn: sqlite3.Connection) -> set:
    return {r[0] for r in conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table'")}


# --------------------------------------------------------------------------- #
# SQLite 通用面 (company_space / legacy spaces)
# --------------------------------------------------------------------------- #

def _plan_owner_rewrites(conn, tables, table, column, report, statements):
    if table not in tables:
        return
    rows = conn.execute(
        f"SELECT rowid, {column} FROM {table}").fetchall()
    report["scanned"] += len(rows)
    for rowid, raw in rows:
        canonical, reason = _classify(raw)
        if canonical is None:
            continue
        if reason:
            report["conflicts"].append(
                {"table": table, "from": raw, "to": canonical,
                 "reason": reason})
            continue
        report["planned"] += 1
        report["actions"].append(
            {"kind": "rewrite", "table": table, "column": column,
             "from": raw, "to": canonical})
        statements.append(
            (f"UPDATE {table} SET {column}=? WHERE rowid=?",
             (canonical, rowid), "renamed"))


def _plan_membership_merge(conn, tables, table, principal_col, time_col,
                           report, statements):
    if table not in tables:
        return
    rows = conn.execute(
        f"SELECT rowid, space_id, {principal_col}, role, {time_col} "
        f"FROM {table}").fetchall()
    report["scanned"] += len(rows)
    groups: Dict[Tuple[str, str], list] = {}
    for row in rows:
        raw = row[2]
        canonical, reason = _classify(raw)
        if reason:
            report["conflicts"].append(
                {"table": table, "space_id": row[1], "from": raw,
                 "to": canonical, "reason": reason})
            continue
        key = (row[1], canonical if canonical is not None else raw)
        groups.setdefault(key, []).append(row)
    for (space_id, canonical), members in sorted(groups.items()):
        if all(m[2] == canonical for m in members):
            continue  # 无影子行
        # 最高角色胜; 同角色最早加入胜; 再同则规范拼写胜.
        survivor = max(members, key=lambda m: (
            _ROLE_RANK.get(str(m[3]), 0), -(m[4] or 0),
            1 if m[2] == canonical else 0))
        best_role = survivor[3]
        earliest = min(m[4] for m in members if m[4] is not None)
        for m in members:
            if m[0] != survivor[0]:
                report["planned"] += 1
                report["actions"].append(
                    {"kind": "merge_drop", "table": table,
                     "space_id": space_id, "from": m[2], "to": canonical,
                     "role": m[3]})
                statements.append(
                    (f"DELETE FROM {table} WHERE rowid=?", (m[0],), "merged"))
        if survivor[2] != canonical or survivor[3] != best_role \
                or survivor[4] != earliest:
            report["planned"] += 1
            report["actions"].append(
                {"kind": "rename", "table": table, "space_id": space_id,
                 "from": survivor[2], "to": canonical, "role": best_role})
            statements.append((
                f"UPDATE {table} SET {principal_col}=?, role=?, "
                f"{time_col}=? WHERE rowid=?",
                (canonical, best_role, earliest, survivor[0]), "renamed"))


def _plan_file_map(conn, tables, report, statements):
    if "file_space_map" not in tables:
        return
    rows = conn.execute(
        "SELECT rowid, owner, space_id, area FROM file_space_map").fetchall()
    report["scanned"] += len(rows)
    groups: Dict[Tuple[str, str, str], list] = {}
    for row in rows:
        canonical, reason = _classify(row[1])
        if reason:
            report["conflicts"].append(
                {"table": "file_space_map", "from": row[1],
                 "to": canonical, "reason": reason})
            continue
        key = (row[2], row[3], canonical if canonical is not None else row[1])
        groups.setdefault(key, []).append((row, canonical))
    for (space_id, area, canonical), members in sorted(groups.items()):
        shadows = [(r, c) for r, c in members if c is not None]
        if not shadows:
            continue
        if len(members) > 1:
            for row, _c in shadows:
                report["conflicts"].append(
                    {"table": "file_space_map", "space_id": space_id,
                     "area": area, "from": row[1], "to": canonical,
                     "reason": "file_map_conflict"})
            continue
        row = shadows[0][0]
        report["planned"] += 1
        report["actions"].append(
            {"kind": "rename", "table": "file_space_map",
             "space_id": space_id, "area": area,
             "from": row[1], "to": canonical})
        statements.append(
            ("UPDATE file_space_map SET owner=? WHERE rowid=?",
             (canonical, row[0]), "renamed"))


def _plan_company(conn):
    report, statements = _new_report(), []
    tables = _tables(conn)
    _plan_owner_rewrites(conn, tables, "companies", "owner",
                         report, statements)
    _plan_membership_merge(conn, tables, "space_memberships",
                           "principal_id", "created_at", report, statements)
    _plan_file_map(conn, tables, report, statements)
    return report, statements


def _plan_legacy(conn):
    report, statements = _new_report(), []
    tables = _tables(conn)
    _plan_owner_rewrites(conn, tables, "spaces", "owner", report, statements)
    _plan_membership_merge(conn, tables, "space_members",
                           "principal", "joined_at", report, statements)
    _plan_owner_rewrites(conn, tables, "space_tasks", "assignee",
                         report, statements)
    return report, statements


def _run_sqlite_surface(path: Optional[str], planner, apply: bool,
                        backup: bool) -> Dict[str, Any]:
    if not path or not os.path.exists(path):
        return _new_report()
    conn = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    try:
        report, _statements = planner(conn)
    finally:
        conn.close()
    if not apply or report["planned"] == 0:
        return report
    backup_path = _backup_sqlite(path) if backup else None
    conn = sqlite3.connect(path, timeout=5.0)
    try:
        conn.execute("BEGIN IMMEDIATE")
        # 事务内重计划, 防 dry 扫描与写之间的数据变化.
        report, statements = planner(conn)
        report["backup"] = backup_path
        for sql, params, counter in statements:
            conn.execute(sql, params)
            report[counter] += 1
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
    return report


# --------------------------------------------------------------------------- #
# 身份面 (JSON / SQLite)
# --------------------------------------------------------------------------- #

def _auth_ok(entry: Dict[str, Any], tag: Any, kind: str) -> Tuple[bool, bool]:
    """(可改, 需重签). 验不过/补签风险一律不可改."""
    key = P.integrity_key()
    if key and tag:
        matches = (P.tag_matches(entry, key, tag) if kind == "human"
                   else P.account_tag_matches(entry, key, tag))
        return (True, True) if matches else (False, False)
    if not key and not tag:
        return True, False
    return False, False


def _plan_identity(humans: List[Dict[str, Any]],
                   accounts: Dict[str, Dict[str, Any]]):
    """返回 (report, new_humans, new_accounts); 不改入参."""
    report = _new_report()
    report["scanned"] = len(humans) + len(accounts)
    key = P.integrity_key()

    # --- human_identities ---
    new_humans = [dict(h) for h in humans]
    groups: Dict[str, List[int]] = {}
    for idx, entry in enumerate(new_humans):
        raw = entry.get(P.FIELD_PRINCIPAL)
        canonical, reason = _classify(raw)
        if reason:
            report["conflicts"].append(
                {"table": "human_identities", "from": raw, "to": canonical,
                 "reason": reason})
            continue
        groups.setdefault(canonical if canonical is not None else raw,
                          []).append(idx)
    for canonical, idxs in sorted(groups.items()):
        shadows = [i for i in idxs
                   if new_humans[i].get(P.FIELD_PRINCIPAL) != canonical]
        if not shadows:
            continue
        if len(idxs) > 1:
            for i in shadows:
                report["conflicts"].append(
                    {"table": "human_identities",
                     "from": new_humans[i].get(P.FIELD_PRINCIPAL),
                     "to": canonical, "reason": "identity_conflict"})
            continue
        entry = new_humans[shadows[0]]
        ok, resign = _auth_ok(entry, entry.get(P.FIELD_INTEGRITY), "human")
        if not ok:
            report["conflicts"].append(
                {"table": "human_identities",
                 "from": entry.get(P.FIELD_PRINCIPAL), "to": canonical,
                 "reason": "integrity_unverifiable"})
            continue
        report["planned"] += 1
        report["actions"].append(
            {"kind": "rename", "table": "human_identities",
             "from": entry.get(P.FIELD_PRINCIPAL), "to": canonical})
        entry[P.FIELD_PRINCIPAL] = canonical
        if resign:
            entry[P.FIELD_INTEGRITY] = P.compute_row_tag(entry, key)
        else:
            entry.pop(P.FIELD_INTEGRITY, None)

    # --- account_tree ---
    # 先定哪些规范名可改名/可被引用改指.
    acct_groups: Dict[str, List[str]] = {}
    for raw in accounts:
        canonical, reason = _classify(raw)
        if reason:
            report["conflicts"].append(
                {"table": "account_tree", "from": raw, "to": canonical,
                 "reason": reason})
            continue
        acct_groups.setdefault(canonical if canonical is not None else raw,
                               []).append(raw)
    rename_to: Dict[str, str] = {}       # 影子键 -> 规范名 (已过冲突关)
    blocked_refs = set()                 # 引用不可改指的规范名
    for canonical, raws in sorted(acct_groups.items()):
        shadows = [r for r in raws if r != canonical]
        if not shadows:
            continue
        if len(raws) > 1:
            for raw in shadows:
                report["conflicts"].append(
                    {"table": "account_tree", "from": raw, "to": canonical,
                     "reason": "identity_conflict"})
            if canonical not in raws:
                blocked_refs.add(canonical)
            continue
        rename_to[shadows[0]] = canonical

    new_accounts: Dict[str, Dict[str, Any]] = {}
    for raw, record in accounts.items():
        raw_canonical, _raw_reason = _classify(raw)
        if raw_canonical is not None and raw not in rename_to:
            # 影子行改名被冲突/保留名拦下: 整行不动, 不做部分迁移
            # (如只改 root_id 会让 root 与 principal 不一致).
            new_accounts[raw] = record
            continue
        normalized = P._normalize_account_record(
            {**record, P.FIELD_PRINCIPAL: raw})
        target = rename_to.get(raw, raw)
        # Classify the RAW stored refs: _normalize_account_record
        # already canonicalizes parent/root, so classifying the
        # normalized values hid every shadow ref (no rewrite
        # planned, kid rows never migrated or counted).
        new_parent, parent_reason = _classify(record.get(P.FIELD_PARENT_ID))
        new_root, root_reason = _classify(record.get(P.FIELD_ROOT_ID))
        changes = []
        if target != raw:
            changes.append(("principal", raw, target))
        ref_parent = normalized.get(P.FIELD_PARENT_ID)
        if new_parent is not None and not parent_reason \
                and new_parent not in blocked_refs:
            ref_parent = new_parent
            changes.append(("parent_id", record.get(P.FIELD_PARENT_ID),
                            new_parent))
        ref_root = normalized.get(P.FIELD_ROOT_ID)
        if new_root is not None and not root_reason \
                and new_root not in blocked_refs:
            ref_root = new_root
            changes.append(("root_id", record.get(P.FIELD_ROOT_ID),
                            new_root))
        if not changes:
            new_accounts[raw] = record
            continue
        ok, resign = _auth_ok(normalized, record.get(P.FIELD_INTEGRITY),
                              "account")
        if not ok:
            report["conflicts"].append(
                {"table": "account_tree", "from": raw, "to": target,
                 "reason": "integrity_unverifiable"})
            if target != raw and target not in accounts:
                # 本行改不了名, 已计划改指它的引用也须回滚: 标记后
                # 由第二遍修正 (见下).
                blocked_refs.add(target)
            new_accounts[raw] = record
            continue
        updated = dict(normalized)
        updated[P.FIELD_PRINCIPAL] = target
        updated[P.FIELD_PARENT_ID] = ref_parent
        updated[P.FIELD_ROOT_ID] = ref_root
        if resign:
            updated[P.FIELD_INTEGRITY] = P.compute_account_tag(updated, key)
        else:
            updated.pop(P.FIELD_INTEGRITY, None)
        # 保留 bookkeeping 原值 (normalized 已带, 缺省才补).
        for field in (P.FIELD_CREATED_AT, P.FIELD_SOURCE):
            if record.get(field):
                updated[field] = record[field]
        new_accounts[target] = updated
        for field, old, new in changes:
            report["planned"] += 1
            report["actions"].append(
                {"kind": "rename" if field == "principal" else "rewrite_ref",
                 "table": "account_tree", "field": field,
                 "from": old, "to": new, "principal": target})

    # 第二遍: 引用改指了最终没改成的规范名 -> 回滚该行引用并重签/计数.
    # (仅当影子账号行因完整性验不过被拦时发生.)
    if blocked_refs:
        fixed: Dict[str, Dict[str, Any]] = {}
        for raw_key, record in new_accounts.items():
            original = accounts.get(raw_key)
            if original is None or record is original:
                fixed[raw_key] = record
                continue
            revert = False
            for field in (P.FIELD_PARENT_ID, P.FIELD_ROOT_ID):
                value = record.get(field)
                if value in blocked_refs:
                    # 原引用是影子拼写, 还原为原拼写.
                    orig_value = original.get(field)
                    if orig_value != value:
                        record = dict(record)
                        record[field] = orig_value
                        revert = True
            if revert:
                if P.integrity_key() and record.get(P.FIELD_INTEGRITY):
                    record[P.FIELD_INTEGRITY] = P.compute_account_tag(
                        record, P.integrity_key())
                report["actions"] = [
                    a for a in report["actions"]
                    if not (a.get("table") == "account_tree"
                            and a.get("kind") == "rewrite_ref"
                            and a.get("principal") == raw_key
                            and a.get("to") in blocked_refs)]
                report["planned"] = len(report["actions"])
            fixed[raw_key] = record
        new_accounts = fixed
    return report, new_humans, new_accounts


def _identity_sqlite_load(path: str):
    humans: List[Dict[str, Any]] = []
    accounts: Dict[str, Dict[str, Any]] = {}
    conn = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row
    try:
        tables = _tables(conn)
        if "human_identities" in tables:
            for row in conn.execute(
                    "SELECT principal, display_name, permissions, scope, "
                    "registered_at, source, trust_score, integrity "
                    "FROM human_identities ORDER BY principal"):
                humans.append({
                    P.FIELD_PRINCIPAL: row["principal"],
                    P.FIELD_DISPLAY_NAME: row["display_name"],
                    P.FIELD_PERMISSIONS: P._decode_permissions(
                        row["permissions"]),
                    P.FIELD_SCOPE: row["scope"],
                    P.FIELD_REGISTERED_AT: row["registered_at"],
                    P.FIELD_SOURCE: row["source"],
                    P.FIELD_TRUST_SCORE: row["trust_score"],
                    P.FIELD_INTEGRITY: row["integrity"],
                })
        if "account_tree" in tables:
            for row in conn.execute(
                    "SELECT principal, parent_id, depth, root_id, "
                    "permissions, allow_superior_key_use, key_auth_source, "
                    "status, security_epoch, activation_hash, "
                    "activation_expires_at, activation_attempts, "
                    "recovery_hash, created_at, updated_at, source, "
                    "integrity FROM account_tree ORDER BY principal"):
                record = {
                    P.FIELD_PRINCIPAL: row["principal"],
                    P.FIELD_PARENT_ID: row["parent_id"],
                    P.FIELD_DEPTH: row["depth"],
                    P.FIELD_ROOT_ID: row["root_id"],
                    P.FIELD_PERMISSIONS: P._decode_permissions(
                        row["permissions"]),
                    P.FIELD_ALLOW_SUPERIOR_KEY_USE: bool(
                        row["allow_superior_key_use"]),
                    P.FIELD_KEY_AUTH_SOURCE: row["key_auth_source"],
                    P.FIELD_ACCOUNT_STATUS: row["status"],
                    P.FIELD_SECURITY_EPOCH: row["security_epoch"],
                    P.FIELD_ACTIVATION_HASH: row["activation_hash"],
                    P.FIELD_ACTIVATION_EXPIRES_AT:
                        row["activation_expires_at"],
                    P.FIELD_ACTIVATION_ATTEMPTS: row["activation_attempts"],
                    P.FIELD_RECOVERY_HASH: row["recovery_hash"],
                    P.FIELD_CREATED_AT: row["created_at"],
                    P.FIELD_UPDATED_AT: row["updated_at"],
                    P.FIELD_SOURCE: row["source"],
                    P.FIELD_INTEGRITY: row["integrity"],
                }
                accounts[row["principal"]] = record
    finally:
        conn.close()
    return humans, accounts


def _run_identity_sqlite(path: str, apply: bool, backup: bool):
    humans, accounts = _identity_sqlite_load(path)
    report, new_humans, new_accounts = _plan_identity(humans, accounts)
    if not apply or report["planned"] == 0:
        return report
    backup_path = _backup_sqlite(path) if backup else None
    conn = sqlite3.connect(path, timeout=5.0)
    try:
        conn.execute("BEGIN IMMEDIATE")
        # 事务内以最新数据重计划后落写.
        humans, accounts = _identity_sqlite_load(path)
        report, new_humans, new_accounts = _plan_identity(humans, accounts)
        report["backup"] = backup_path
        old_h = {h[P.FIELD_PRINCIPAL]: h for h in humans}
        for entry in new_humans:
            # 改名行: 规范名不在旧集且旧影子行消失.
            if entry[P.FIELD_PRINCIPAL] not in old_h:
                shadow = next(
                    raw for raw in old_h
                    if normalize_principal(raw) == entry[P.FIELD_PRINCIPAL]
                    and raw != entry[P.FIELD_PRINCIPAL])
                conn.execute(
                    "UPDATE human_identities SET principal=?, integrity=? "
                    "WHERE principal=?",
                    (entry[P.FIELD_PRINCIPAL],
                     entry.get(P.FIELD_INTEGRITY), shadow))
                report["renamed"] += 1
        for target, record in new_accounts.items():
            original = accounts.get(target)
            if original is not None and record is original:
                continue
            shadow = target if target in accounts else next(
                raw for raw in accounts
                if normalize_principal(raw) == target and raw != target)
            conn.execute(
                "UPDATE account_tree SET principal=?, parent_id=?, "
                "root_id=?, integrity=? WHERE principal=?",
                (target, record.get(P.FIELD_PARENT_ID),
                 record.get(P.FIELD_ROOT_ID),
                 record.get(P.FIELD_INTEGRITY), shadow))
            report["renamed"] += 1
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
    return report


def _run_identity_json(path: str, apply: bool, backup: bool):
    try:
        with open(path, "r", encoding="utf-8") as handle:
            payload = json.load(handle)
    except (OSError, ValueError):
        report = _new_report()
        report["conflicts"].append(
            {"table": "human_identities", "from": path, "to": None,
             "reason": "torn_document"})
        return report
    if isinstance(payload, list):
        document: Dict[str, Any] = {"humans": payload}
    elif isinstance(payload, dict):
        document = payload
    else:
        report = _new_report()
        report["conflicts"].append(
            {"table": "human_identities", "from": path, "to": None,
             "reason": "torn_document"})
        return report
    humans = [h for h in (document.get("humans") or [])
              if isinstance(h, dict)]
    accounts = document.get("accounts") \
        if isinstance(document.get("accounts"), dict) else {}
    accounts = {k: v for k, v in accounts.items() if isinstance(v, dict)}
    report, new_humans, new_accounts = _plan_identity(humans, accounts)
    if not apply or report["planned"] == 0:
        return report
    backup_path = _backup_file(path) if backup else None
    report["backup"] = backup_path
    store = P.JsonFileStore(path)
    with store._write_transaction():
        fresh = store._read_document()
        if store.last_salvage_report:
            report["conflicts"].append(
                {"table": "human_identities", "from": path, "to": None,
                 "reason": "torn_document"})
            report["planned"] = 0
            report["actions"] = []
            return report
        humans = [h for h in (fresh.get("humans") or [])
                  if isinstance(h, dict)]
        accounts = fresh.get("accounts") \
            if isinstance(fresh.get("accounts"), dict) else {}
        accounts = {k: v for k, v in accounts.items()
                    if isinstance(v, dict)}
        report, new_humans, new_accounts = _plan_identity(humans, accounts)
        report["backup"] = backup_path
        if report["planned"] == 0:
            return report
        fresh["humans"] = new_humans
        if "accounts" in fresh or new_accounts:
            fresh["accounts"] = new_accounts
        if not store._write_document(fresh):
            raise OSError(f"could not write identity file {path!r}")
        report["renamed"] = sum(
            1 for a in report["actions"] if a["kind"] == "rename")
    return report


def migrate_shadow_principals(
        *, identity_location: Optional[str] = None,
        identity_backend: Optional[str] = None,
        company_db: Optional[str] = None,
        legacy_db: Optional[str] = None,
        apply: bool = False, backup: bool = True) -> Dict[str, Any]:
    """扫描/迁移三面影子 principal. 缺失面按零行, 不创建文件."""
    result: Dict[str, Any] = {"apply": bool(apply)}
    if identity_location and os.path.exists(identity_location):
        if (identity_backend or P.BACKEND_FILE) == P.BACKEND_SQLITE:
            result["identity"] = _run_identity_sqlite(
                identity_location, apply, backup)
        else:
            result["identity"] = _run_identity_json(
                identity_location, apply, backup)
    else:
        result["identity"] = _new_report()
    result["company"] = _run_sqlite_surface(
        company_db, _plan_company, apply, backup)
    result["legacy"] = _run_sqlite_surface(
        legacy_db, _plan_legacy, apply, backup)
    return result
