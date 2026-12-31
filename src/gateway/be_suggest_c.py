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
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Dict, Optional

from fastapi import APIRouter

from src.common.sqlite_connection import connect_sqlite
from src.common.attachment_value import (
    email_attachment_facts, judged_email_verdict)
from src.common.callback_value import (
    attempts_cap_or_default,
    backoff_or_default,
    callback_id_or_empty,
    delivery_counts_or_empty,
    delivery_error_label,
    delivery_id_or_none,
    delivery_secret_or_none,
    is_delivered_status,
    retry_after_or_none,
    webhook_payload_text_or_none,
    webhook_url_or_none,
)


# ---------------------------------------------------------------- 整包验证
_MAX_ARCHIVE_MEMBERS = 10001
_MAX_MANIFEST_BYTES = 16 * 1024 * 1024


def _judge(method: str, params: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine import suggest_c_judgement as contract

    return contract.judge(method, params)


def verify_export_archive(data: bytes) -> dict[str, Any]:
    """导入前验证整包：格式、成员路径安全、逐成员 sha256（清单有则核）。

    判定（problems 选取与序、校验计数、format 门、清单成员
    缺失/不符序、import_supported 排序）唯一权威是 TS 核心
    ``sidecar/src/suggest-c-judgement.ts``（双引擎 163A，IPC
    ``suggest.c``，global_legacy 信封）；本函数只做 zip/json/
    sha256 探针与文案本地回填，成员名/清单原文不进 IPC。
    核心不可用 fail-closed 抛错，绝不编造验证结论。
    """
    try:
        archive = zipfile.ZipFile(io.BytesIO(data))
    except zipfile.BadZipFile:
        verdict = _judge("bundle_verify", {"bad_zip": True})
        return {"ok": False, "problems": ["不是有效的 ZIP 整包"],
                "members": 0}
    names = archive.namelist()
    if len(names) > _MAX_ARCHIVE_MEMBERS:
        return {"ok": False, "problems": ["整包条目过多"],
                "members": len(names)}
    unsafe = [name.startswith("/") or ".." in Path(name).parts
              for name in names]
    manifest: Any = {}
    manifest_state = "ok"
    if "manifest.json" not in names:
        manifest_state = "missing"
    else:
        try:
            with archive.open("manifest.json") as stream:
                raw_manifest = stream.read(_MAX_MANIFEST_BYTES + 1)
            if len(raw_manifest) > _MAX_MANIFEST_BYTES:
                raise ValueError("manifest too large")
            manifest = json.loads(raw_manifest)
        except Exception:
            manifest_state = "parse_error"
            manifest = {}
    errors: dict[str, Exception] = {}
    manifest_truthy = bool(manifest)
    format_ok = False
    manifest_error = None
    if manifest_truthy:
        try:
            format_ok = str(manifest.get("format") or "").startswith(
                "jarvis.")
        except Exception as exc:  # 非 dict 清单在 format 读处抛
            manifest_error = "format_get"
            errors["manifest_format_get"] = exc
    checksums: Any = {}
    if manifest_error is None:
        try:
            checksums = manifest.get("member_sha256") or {}
        except Exception as exc:  # falsy 非 dict 清单在此抛
            manifest_error = "checksums_get"
            errors["manifest_checksums_get"] = exc
    checksum_rows: list[dict[str, Any]] = []
    checksum_names: list[Any] = []
    checksums_error = False
    if manifest_error is None:
        try:
            items = list(checksums.items())
        except Exception as exc:
            checksums_error = True
            errors["checksums_items"] = exc
            items = []
        for name, expected in items:
            checksum_names.append(name)
            row: dict[str, Any] = {"present": name in names,
                                   "match": False, "read_error": False}
            if row["present"]:
                try:
                    digest = hashlib.sha256()
                    with archive.open(name) as stream:
                        while chunk := stream.read(1024 * 1024):
                            digest.update(chunk)
                    actual = digest.hexdigest()
                    row["match"] = hmac.compare_digest(
                        actual, str(expected))
                except Exception as exc:
                    row["read_error"] = True
                    errors[f"checksum_read:{len(checksum_rows)}"] = exc
            checksum_rows.append(row)
    import_keys: list[str] = []
    import_error = False
    if manifest_error is None and not checksums_error:
        try:
            import_keys = list(
                (manifest.get("import_supported") or {}).keys())
        except Exception as exc:
            import_error = True
            errors["import_supported_keys"] = exc
    verdict = _judge("bundle_verify", {
        "bad_zip": False,
        "member_count": len(names),
        "unsafe": unsafe,
        "manifest_state": manifest_state,
        "manifest_truthy": manifest_truthy,
        "format_ok": format_ok,
        "manifest_error": manifest_error,
        "checksums_error": checksums_error,
        "checksums": checksum_rows,
        "import_supported_error": import_error,
        "import_supported_keys": import_keys,
    })
    if verdict.get("error_source"):
        raise errors[verdict["error_source"]]
    problems: list[str] = []
    for problem in verdict["problems"]:
        code = problem["code"]
        if code == "unsafe_member":
            problems.append(
                f"成员路径不安全：{names[problem['index']]}")
        elif code == "manifest_missing":
            problems.append("缺 manifest.json")
        elif code == "manifest_parse":
            problems.append("manifest.json 不是有效 JSON")
        elif code == "format":
            problems.append("manifest format 不是 JARVIS 整包格式")
        elif code == "checksum_missing":
            problems.append(
                f"清单成员缺失：{checksum_names[problem['index']]}")
        elif code == "checksum_mismatch":
            problems.append(
                f"成员校验和不符：{checksum_names[problem['index']]}")
    return {"ok": verdict["ok"], "problems": problems,
            "members": verdict["members"],
            "verified_members": verdict["verified_members"],
            "format": manifest.get("format")
            if isinstance(manifest, dict) else None,
            "import_supported": verdict["import_supported"]}


def member_checksums(members: dict[str, bytes]) -> dict[str, str]:
    """成员校验和：键序判定归 TS 核心，sha256 探针留本地。"""
    if not isinstance(members, dict):
        raise TypeError("members must be a dict")
    for _name, _content in members.items():
        if not isinstance(_name, str) or not _name.strip() \
                or len(_name) > 1024:
            raise ValueError("invalid member name")
        if not isinstance(_content, (bytes, bytearray)):
            raise TypeError("member content must be bytes")
    errors: dict[str, Exception] = {}
    keys: list[Any] = []
    hashes: list[str] = []
    hash_errors: list[bool] = []
    sort_error = False
    try:
        items = list(members.items())
        keys = [name for name, _ in items]
        sorted(keys)
    except Exception as exc:
        sort_error = True
        errors["sort_keys"] = exc
        items = []
    for index, (_name, content) in enumerate(items):
        try:
            hashes.append(hashlib.sha256(content).hexdigest())
            hash_errors.append(False)
        except Exception as exc:
            hashes.append("")
            hash_errors.append(True)
            errors[f"hash:{index}"] = exc
    verdict = _judge("member_checksums", {
        "sort_error": sort_error,
        "keys": [{"kind": "num" if isinstance(k, (int, float))
                  and not isinstance(k, bool) else "str",
                  "text": repr(k) if isinstance(k, float) else str(k)}
                 for k in keys],
        "hash_errors": hash_errors,
    })
    if verdict.get("error_source"):
        raise errors[verdict["error_source"]]
    return {keys[i]: hashes[i] for i in verdict["order"]}


# ---------------------------------------------------------------- 插件套件
def plugin_scaffold(name: str) -> dict[str, Any]:
    """插件开发套件脚手架：清单模板（权限声明走 skill_manifest 词表）。

    slug 判定归 TS 核心；strip/lower/isalnum 探针留本地，
    原名不进 IPC、逐字本地回填。
    """
    errors: dict[str, Exception] = {}
    lowered = ""
    name_error = False
    try:
        lowered = name.strip().lower()
    except Exception as exc:
        name_error = True
        errors["name"] = exc
    chars: list[dict[str, Any]] = []
    lowered_chars: list[Any] = []
    if not name_error:
        try:
            lowered_chars = list(lowered)
        except Exception as exc:
            name_error = True
            errors["name"] = exc
    for index, ch in enumerate(lowered_chars):
        row: dict[str, Any] = {"alnum": False, "dash": ch == "-",
                               "underscore": ch == "_", "error": False}
        try:
            row["alnum"] = bool(ch.isalnum())
        except Exception as exc:
            row["error"] = True
            errors[f"char:{index}"] = exc
        chars.append(row)
    verdict = _judge("plugin_scaffold", {
        "name_error": name_error, "chars": chars})
    if verdict.get("error_source"):
        raise errors[verdict["error_source"]]
    slug = "".join(
        ch if action == "keep" else "-"
        for ch, action in zip(lowered_chars, verdict["actions"]))
    return {"name": "my-plugin" if verdict["fallback"] else slug,
            "version": "0.1.0",
            "description": "", "entry": "main.py",
            "permissions": {"actions": [], "files": [], "accounts": [],
                            "network": []},
            "tests": ["tests/test_plugin.py"]}


def plugin_validate(package: dict[str, Any]) -> dict[str, Any]:
    """套件校验：结构 + 权限清单规范化 + 入口/测试文件声明齐全。

    problems 选取与序归 TS 核心；权限清单规范化仍归
    skill_manifest 既有 TS 核，包原文不进 IPC。
    """
    from .skill_manifest import SkillManifestError, normalize_permission_manifest

    errors: dict[str, Exception] = {}
    field_names = ("name", "version", "entry")
    fields: list[dict[str, Any]] = []
    for index, field in enumerate(field_names):
        row: dict[str, Any] = {"error": False, "present": False}
        try:
            row["present"] = bool(
                str(package.get(field) or "").strip())
        except Exception as exc:
            row["error"] = True
            errors[f"field:{index}"] = exc
        fields.append(row)
    manifest = None
    manifest_state = "ok"
    manifest_problem = ""
    try:
        manifest = normalize_permission_manifest(
            package.get("permissions"))
    except SkillManifestError as exc:
        manifest_state = "skill_error"
        manifest_problem = str(exc)
    except Exception as exc:
        manifest_state = "other_error"
        errors["manifest"] = exc
    tests_present = False
    tests_error = False
    try:
        tests_present = bool(package.get("tests"))
    except Exception as exc:
        tests_error = True
        errors["tests"] = exc
    verdict = _judge("plugin_validate", {
        "fields": fields,
        "manifest_state": manifest_state,
        "tests_error": tests_error,
        "tests_present": tests_present,
    })
    if verdict.get("error_source"):
        raise errors[verdict["error_source"]]
    problems: list[str] = []
    for problem in verdict["problems"]:
        if problem["code"] == "missing_field":
            problems.append(f"缺 {field_names[problem['index']]}")
        elif problem["code"] == "manifest_error":
            problems.append(manifest_problem)
        elif problem["code"] == "missing_tests":
            problems.append("缺 tests 声明（套件要求带测试）")
    return {"ok": verdict["ok"], "problems": problems,
            "permission_manifest": manifest,
            "requires_approval": (manifest or {}).get(
                "requires_approval", [])}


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
        return connect_sqlite(str(self._path), timeout=5.0)

    @staticmethod
    def sign(secret: str, payload: bytes) -> str:
        clean_secret = delivery_secret_or_none(secret)
        if not clean_secret:
            raise ValueError("webhook secret 不合法")
        if type(payload) is bytearray:
            payload = bytes(payload)
        if type(payload) is not bytes:
            raise ValueError("webhook payload 不合法")
        return "sha256=" + hmac.new(
            clean_secret.encode(), payload, hashlib.sha256).hexdigest()

    def enqueue(self, url: str, payload: Dict[str, Any], *,
                space_id: str = "") -> int:
        # 判定归 callback_value 唯一权威：任意 URL（含回环/元数据/
        # file/userinfo）与非 dict/不可序列化/超大 payload 此前
        # 原样落盘待投递，现入队即拒绝不落盘。
        clean_url = webhook_url_or_none(url)
        if clean_url is None:
            raise ValueError("webhook url 不合法或指向非公网地址")
        payload_text = webhook_payload_text_or_none(payload)
        if payload_text is None:
            raise ValueError("webhook payload 必须是 dict 且 JSON 可序列化、≤256KiB")
        if type(space_id) is not str or (
                space_id and callback_id_or_empty(space_id) != space_id):
            raise ValueError("webhook space_id 不合法")
        with self._db() as db:
            cur = db.execute(
                "INSERT INTO webhook_deliveries"
                "(url,payload,status,attempts,last_error,created_at,space_id)"
                " VALUES (?,?, 'pending',0,'',?,?)",
                (clean_url, payload_text,
                 datetime.now(timezone.utc).isoformat(), space_id))
            return int(cur.lastrowid)

    def deliver(self, delivery_id: int, *, secret: str = "",
                sender: Optional[Callable[..., Any]] = None,
                max_attempts: int = 3,
                backoff_base_seconds: float = 0.5) -> Dict[str, Any]:
        # Bounded backoff (retry sweep 2026-12-26): exponential wait,
        # capped, honouring a finite Retry-After up to 60s. 形状判定
        # 归 callback_value（webhook-check-b）：id/secret/重试参数/
        # 错误呈现全判定，垃圾不发送、不崩、不回吐原文。
        from tenacity import Retrying, stop_after_attempt
        clean_id = delivery_id_or_none(delivery_id)
        if clean_id is None:
            return {"ok": False, "status": "not_found"}
        attempts_cap = attempts_cap_or_default(max_attempts)
        base = backoff_or_default(backoff_base_seconds)
        with self._db() as db:
            row = db.execute(
                "SELECT url,payload,status,attempts FROM webhook_deliveries"
                " WHERE id=?", (clean_id,)).fetchone()
        if row is None:
            return {"ok": False, "status": "not_found"}
        url, payload_text, status, stored_attempts = row
        # 只有 pending 可投递：已 delivered 再 deliver 重复发送、
        # dead 直调绕过 replay 门，此前全照发。delivering 是并发
        # claim 中，如实报不重复发。
        if status == "delivered":
            return {"ok": True, "status": "delivered",
                    "attempts": stored_attempts
                    if type(stored_attempts) is int else 0}
        if status == "dead":
            return {"ok": False, "status": "dead",
                    "error": "only dead deliveries can be replayed"}
        if status == "delivering":
            return {"ok": False, "status": "delivering",
                    "error": "delivery already in progress"}
        if status != "pending":
            self._mark(clean_id, "dead", 0, "stored delivery invalid")
            return {"ok": False, "status": "dead", "attempts": 0,
                    "error": "stored delivery invalid"}
        # 存量行复检：旧版落盘的回环/file URL、坏 payload、非字符串
        # secret 不发送、不崩，如实死信。
        clean_url = webhook_url_or_none(url)
        if clean_url is None or not isinstance(payload_text, str) \
                or len(payload_text.encode("utf-8", "ignore")) > 256 * 1024:
            self._mark(clean_id, "dead", 0, "stored delivery invalid")
            return {"ok": False, "status": "dead", "attempts": 0,
                    "error": "stored delivery invalid"}
        url = clean_url
        clean_secret = delivery_secret_or_none(secret)
        if clean_secret is None:
            self._mark(clean_id, "dead", 0, "webhook secret invalid")
            return {"ok": False, "status": "dead", "attempts": 0,
                    "error": "webhook secret invalid"}
        if sender is not None and not callable(sender):
            self._mark(clean_id, "dead", 0, "webhook sender invalid")
            return {"ok": False, "status": "dead", "attempts": 0,
                    "error": "webhook sender invalid"}
        # 原子 claim：pending→delivering 只有一个赢家，并发 deliver
        # 第二个如实报 delivering，绝不双发。
        with self._db() as db:
            cur = db.execute(
                "UPDATE webhook_deliveries SET status='delivering'"
                " WHERE id=? AND status='pending'", (clean_id,))
            claimed = cur.rowcount == 1
        if not claimed:
            return {"ok": False, "status": "delivering",
                    "error": "delivery already in progress"}
        body = payload_text.encode()
        headers = {"Content-Type": "application/json",
                   "X-Jarvis-Delivery": str(clean_id)}
        if clean_secret:
            headers["X-Jarvis-Signature"] = self.sign(clean_secret, body)
        send = sender or self._httpx_send
        attempts = 0

        class _Retryable(RuntimeError):
            def __init__(self, message, retry_after=None):
                super().__init__(message)
                self.retry_after = retry_after

        def _wait(retry_state):
            exc = retry_state.outcome.exception() \
                if retry_state.outcome else None
            delay = min(30.0, base * (2 ** (retry_state.attempt_number - 1)))
            retry_after = retry_after_or_none(
                getattr(exc, "retry_after", None))
            if retry_after is not None:
                delay = max(delay, retry_after)
            return delay

        try:
            for attempt in Retrying(stop=stop_after_attempt(attempts_cap),
                                    wait=_wait, reraise=True):
                with attempt:
                    attempts += 1
                    response = send(url, content=body, headers=headers)
                    # 只有 2xx 算送达：302 不跟随（签名不外送）也
                    # 不冒充成功，bool/垃圾状态码同样失败重试。
                    status_code = getattr(response, "status_code", None)
                    if not is_delivered_status(status_code):
                        retry_after = None
                        try:
                            hdrs = getattr(response, "headers", None)
                            raw = hdrs.get("Retry-After") \
                                or hdrs.get("retry-after") \
                                if hdrs is not None else None
                            retry_after = retry_after_or_none(raw)
                        except Exception:  # noqa: BLE001 - evil headers
                            retry_after = None
                        raise _Retryable(
                            delivery_error_label(status=status_code),
                            retry_after)
        except Exception as exc:  # noqa: BLE001 - 死信如实记录
            # 错误只留标签：异常原文可能含签名头/令牌，绝不落盘回吐。
            label = str(exc) if isinstance(exc, _Retryable) \
                else delivery_error_label(exc)
            self._mark(clean_id, "dead", attempts, label)
            return {"ok": False, "status": "dead", "attempts": attempts,
                    "error": label}
        self._mark(clean_id, "delivered", attempts, "")
        return {"ok": True, "status": "delivered", "attempts": attempts}

    @staticmethod
    def _httpx_send(url: str, *, content: bytes, headers: Dict[str, str]) -> Any:
        # 真实发送前 net_guard 全验（DNS 逐地址分类+解析固定，
        # 防域名解析到私网/rebinding）；不跟随重定向，签名头
        # 绝不随 302 送去另一主机。注入 sender 的调用方自持
        # 传输层，形状/字面地址判定已在 enqueue/deliver 执行。
        from src.ai.net_guard import assert_safe_runtime_target

        assert_safe_runtime_target(
            url, context="Webhook 投递",
            has_credential=any(
                "signature" in str(name).lower() for name in headers))
        from src.common.http_client import http_request

        return http_request("POST", url, content=content,
                            headers=headers, timeout=10.0,
                            follow_redirects=False)

    def _mark(self, delivery_id: int, status: str, attempts: int,
              error: str) -> None:
        with self._db() as db:
            db.execute(
                "UPDATE webhook_deliveries SET status=?,attempts=?,"
                "last_error=? WHERE id=?",
                (status, attempts, error, delivery_id))

    def replay(self, delivery_id: int, **kwargs: Any) -> Dict[str, Any]:
        """死信重放：只有 dead（或崩溃遗留 delivering）可重放。

        已投递重放会重复发送，拒绝；id 形状判定归 callback_value。
        """
        clean_id = delivery_id_or_none(delivery_id)
        if clean_id is None:
            return {"ok": False, "status": "not_found"}
        with self._db() as db:
            row = db.execute(
                "SELECT status FROM webhook_deliveries WHERE id=?",
                (clean_id,)).fetchone()
            if row is None:
                return {"ok": False, "status": "not_found"}
            if row[0] not in ("dead", "delivering"):
                status = row[0] if row[0] in (
                    "pending", "delivered") else "dead"
                return {"ok": False, "status": status,
                        "error": "only dead deliveries can be replayed"}
            db.execute(
                "UPDATE webhook_deliveries SET status='pending'"
                " WHERE id=? AND status IN ('dead','delivering')",
                (clean_id,))
        return self.deliver(clean_id, **kwargs)

    def counts(self, *, space_id: Optional[str] = None) -> Dict[str, int]:
        if space_id is not None and (
                type(space_id) is not str
                or (space_id and callback_id_or_empty(space_id) != space_id)):
            raise ValueError("webhook space_id 不合法")
        sql = ("SELECT status,COUNT(*) FROM webhook_deliveries")
        args: tuple = ()
        if space_id is not None:
            sql += " WHERE space_id=?"
            args = (space_id,)
        with self._db() as db:
            rows = db.execute(sql + " GROUP BY status", args).fetchall()
        return delivery_counts_or_empty(rows)


# ---------------------------------------------------------------- 邮件/日历
def email_attachment_meta(message: dict[str, Any]) -> list[dict[str, Any]]:
    """邮件附件元数据入箱（只元数据不下载正文，下载走审批）。

    选取/截断/mime 优先序判定归 TS 核心；文件名/mime 原文
    不进 IPC、本地回填。形状判定唯一权威 attachment_value：
    容器/evil 形状不 str() 化、名单封顶、verdict 只认与
    staged facts 精确一致者，垃圾中性拒绝不回吐原文。
    """
    facts = email_attachment_facts(message)
    verdict = judged_email_verdict(_judge("email_meta", {
        "message_error": facts["message_error"],
        "attachments_error": facts["attachments_error"],
        "items": facts["items"],
    }), facts)
    if verdict["error_source"]:
        raise ValueError("邮件附件元数据不合法")
    out: list[dict[str, Any]] = []
    for selected in verdict["selected"]:
        fill = facts["refill"][selected["index"]]
        mime = {"mime": fill["mime"],
                "mime_type": fill["mime_type"],
                "empty": ""}[selected["mime_source"]]
        out.append({
            "filename": fill["filename"][:selected["filename_take"]],
            "mime": mime,
            "size": int(selected["size"]),
        })
    return out


def calendar_conflicts(events: list[Any], start: datetime,
                       end: Optional[datetime]) -> list[dict[str, Any]]:
    """日程冲突判定：与既有事件时间重叠即冲突（同账号面由调用方过滤）。

    重叠选取判定归 TS 核心；标题/id 原文不进 IPC、本地回填，
    比较/isoformat 探针留本地、异常按旧序本地重抛。
    """
    errors: dict[str, Exception] = {}
    end_truthy = False
    end_error = False
    new_end = start
    try:
        end_truthy = bool(end)
        new_end = end or start
    except Exception as exc:
        end_error = True
        errors["end_truthiness"] = exc
    rows: list[dict[str, Any]] = []
    refill: list[dict[str, Any]] = []
    event_list: list[Any] = []
    if not end_error:
        try:
            event_list = list(events)
        except Exception as exc:
            # 旧实现迭代 events 时抛；以首事件错误形态回放。
            rows.append({"start_none": False, "error": "iter",
                         "cmp1": False, "cmp2": False})
            refill.append({})
            errors["event:0:iter"] = exc
            event_list = []
    for index, event in enumerate(event_list):
        row: dict[str, Any] = {"start_none": False, "error": None,
                               "cmp1": False, "cmp2": False}
        fill: dict[str, Any] = {}
        try:
            ev_start = getattr(event, "start", None)
            ev_end = getattr(event, "end", None) or ev_start
            if ev_start is None:
                row["start_none"] = True
            else:
                row["cmp1"] = bool(start < ev_end)
                if row["cmp1"]:
                    row["cmp2"] = bool(ev_start < new_end)
                if row["cmp1"] and row["cmp2"]:
                    fill = {"id": getattr(event, "id", ""),
                            "title": getattr(event, "title", ""),
                            "start": ev_start.isoformat(),
                            "end": ev_end.isoformat()}
        except Exception as exc:
            row["error"] = "probe"
            errors[f"event:{index}:probe"] = exc
        rows.append(row)
        refill.append(fill)
    verdict = _judge("calendar_conflicts", {
        "end_truthy": end_truthy, "end_error": end_error,
        "events": rows,
    })
    if verdict.get("error_source"):
        raise errors[verdict["error_source"]]
    return [refill[i] for i in verdict["conflicts"]]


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
        "pending": 0, "delivering": 0, "delivered": 0, "dead": 0}
    return {"webhook_deliveries": counts,
            "surfaces": ["bundle_verify", "plugin_devkit",
                         "webhook_delivery", "mail_calendar",
                         "browser_isolation"]}


router = APIRouter(prefix="/v1/be-suggest-c", tags=["be-suggest-c"])


@router.get("/status")
def be_suggest_c_status() -> Dict[str, Any]:
    return status_counts()
