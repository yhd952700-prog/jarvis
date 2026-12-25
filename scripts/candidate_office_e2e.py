#!/usr/bin/env python3
"""候选104办公簇逐项 live E2E（2026-12-24）：真起隔离网关逐项真调用。

办公6项 = 排期/会议纪要/文档评论/电子签名/发票识别/名片扫描。
全部走网关 HTTP 真调用 /v1/office/*（+日历事件真种子）；
legally_signed/sent_externally/auto_booked/saved 恒 False 如实核，
不发送、不宣称法律签署、不假 OCR、不自动入账/入库。
隔离：临时数据目录+随机端口+安全种子，不碰生产数据，不填真实 Key。
用法（cwd=仓库根，python=项目 venv）：
    python scripts/candidate_office_e2e.py [--evidence out.json] [--keep]
退出码：0=全部通过；1=有失败。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import secrets
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RESULTS = []
ITEMS = {}


def check(item, name, ok, detail=""):
    RESULTS.append({"item": item, "name": name, "ok": bool(ok),
                    "detail": str(detail)[:600]})
    print(f"[{'PASS' if ok else 'FAIL'}] {item} {name} {detail}", flush=True)
    return bool(ok)


def verdict(item, state):
    ITEMS[item] = state


def _maybe_json(raw):
    try:
        return json.loads(raw or "{}")
    except json.JSONDecodeError:
        return raw


class Client:
    def __init__(self, base):
        self.base = base
        self.token = None

    def req(self, method, path, body=None, token="__default__", timeout=120):
        data = json.dumps(body).encode() if body is not None else None
        headers = {"Content-Type": "application/json"}
        tok = self.token if token == "__default__" else token
        if tok:
            headers["Authorization"] = "Bearer " + tok
        last = None
        for attempt in range(4):
            r = urllib.request.Request(self.base + path, data=data,
                                       method=method, headers=headers)
            try:
                with urllib.request.urlopen(r, timeout=timeout) as resp:
                    return resp.status, _maybe_json(
                        resp.read().decode("utf-8", "replace"))
            except urllib.error.HTTPError as e:
                return e.code, _maybe_json(
                    e.read().decode("utf-8", "replace"))
            except (urllib.error.URLError, ConnectionError, OSError) as e:
                last = e
                time.sleep(3 * (attempt + 1))
        raise last


def dig(obj, *keys):
    cur = obj
    for k in keys:
        if not isinstance(cur, dict):
            return None
        cur = cur.get(k)
    return cur


def find_id(obj):
    if isinstance(obj, dict):
        for k in ("id", "space_id", "company_id", "bot_id"):
            if obj.get(k):
                return str(obj[k])
        for v in obj.values():
            r = find_id(v)
            if r:
                return r
    if isinstance(obj, list):
        for v in obj:
            r = find_id(v)
            if r:
                return r
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--evidence", default="")
    ap.add_argument("--keep", action="store_true")
    ap.add_argument("--boot-timeout", type=float, default=600)
    args = ap.parse_args()
    root = Path(tempfile.mkdtemp(prefix="jarvis-office-e2e-"))
    data, ws = root / "data", root / "ws"
    data.mkdir()
    ws.mkdir()
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    env = dict(os.environ)
    env.update({
        "APP_ENV": "development", "HOST": "127.0.0.1", "PORT": str(port),
        "LOG_LEVEL": "warning", "TMPDIR": "/tmp",
        "JARVIS_DATA_DIR": str(data), "JARVIS_WORKSPACE_ROOT": str(ws),
        "JARVIS_PORT_AUTO_SWITCH": "0",
        "JARVIS_HUMAN_IDENTITIES_BACKEND": "file",
        "JARVIS_HUMAN_IDENTITIES_FILE": str(data / "human_identities.json"),
        "JARVIS_HUMAN_IDENTITIES_INTEGRITY_KEY": secrets.token_hex(32),
        "JARVIS_AUTH_SECRETS_FILE": str(data / "auth_secrets.json"),
        "JARVIS_MODEL_CONFIG_DB": str(data / "model_registry.sqlite3"),
        "JARVIS_MODEL_CONFIG_KEY_FILE": str(data / "model_key.bin"),
        "CONVERSATION_DB_PATH": str(data / "conversation_store.sqlite3"),
        "PERSONAL_CONTEXT_DB_PATH": str(data / "personal_context.sqlite3"),
        "JARVIS_KNOWLEDGE_DB": str(data / "knowledge.sqlite3"),
        "AUDIT_DB_PATH": str(data / "audit.sqlite3"),
        "JARVIS_JWT_REVOCATION_DB": str(data / "revocations.sqlite3"),
        "JARVIS_PERMISSION_CENTER_DB": str(data / "permission_center.db"),
        "JARVIS_OFFICE_COMMENTS_DB": str(data / "office_comments.db"),
        "JARVIS_OFFICE_ESIGN_DB": str(data / "office_esign.db"),
    })
    log_path = root / "gateway.log"
    log = open(log_path, "wb")
    t0 = time.time()
    proc = subprocess.Popen([sys.executable, "-m", "src.gateway"],
                            cwd=str(REPO), env=env, stdout=log,
                            stderr=subprocess.STDOUT, start_new_session=True)
    cli = Client(f"http://127.0.0.1:{port}")
    try:
        return _run(args, root, proc, log, log_path, cli, port, t0)
    except Exception as exc:
        check("harness", "uncaught_exception", False, repr(exc))
        return _finish(args, root, proc, log)


def _run(args, root, proc, log, log_path, cli, port, t0):
    health = None
    deadline = time.time() + args.boot_timeout
    while time.time() < deadline:
        if proc.poll() is not None:
            break
        try:
            st, body = cli.req("GET", "/v1/health", timeout=5, token=None)
            if st == 200:
                health = body
                break
        except Exception:
            pass
        time.sleep(0.5)
    if not check("harness", "gateway_boot_health", health is not None,
                 f"port={port} boot={round(time.time()-t0,1)}s "
                 f"exit={proc.poll()} commit={dig(health, 'commit')}"):
        print(log_path.read_text(errors="replace")[-3000:])
        return _finish(args, root, proc, log)

    st, sess = cli.req("POST", "/v1/auth/local-session", {}, token=None)
    cli.token = (dig(sess, "token") or dig(sess, "access_token")
                 or dig(sess, "session", "token"))
    check("harness", "local_session", st == 200 and bool(cli.token),
          f"status={st}")

    spaces = {}
    for tag in ("A", "B"):
        st, comp = cli.req("POST", "/v1/companies",
                           {"name": f"办公E2E公司{tag}-{secrets.token_hex(3)}"})
        cid = dig(comp, "company", "company_id") or find_id(comp)
        st2, sp = cli.req("GET", f"/v1/companies/{cid}/space") if cid else (0, {})
        sid = dig(sp, "space", "space_id") or dig(comp, "company", "space_id")
        spaces[tag] = (cid, sid)
        check("harness", f"create_space_{tag}",
              st == 201 and bool(cid) and bool(sid), f"space={sid}")
    (cid_a, sid_a), (_cid_b, sid_b) = spaces["A"], spaces["B"]
    st, bot = cli.req("POST", "/v1/workbench/bots",
                      {"name": "JARVIS CEO", "job": "总负责人",
                       "company_id": cid_a, "space_id": sid_a})
    check("harness", "create_bot", st == 201, f"status={st}")

    # --- 权限负例 ---
    st, _ = cli.req("GET", f"/v1/office/doc-comments?space_id={sid_a}"
                           "&doc_id=doc1", token=None)
    check("权限门", "unauth_doc_comments_rejected", st in (401, 403),
          f"status={st}")
    st, _ = cli.req("POST", "/v1/office/invoice-fields/parse",
                    {"space_id": sid_a, "text": "发票号码：1"}, token=None)
    check("权限门", "unauth_invoice_rejected", st in (401, 403),
          f"status={st}")
    st, _ = cli.req("POST", "/v1/office/scheduling/conflicts", {
        "space_id": "nope-e2e", "start": "2026-12-24T09:30:00+00:00",
        "end": "2026-12-24T10:30:00+00:00"})
    check("权限门", "fake_space_404", st == 404, f"status={st}")

    # --- 排期：日历事件真种子 -> 冲突/空档 ---
    st, ev = cli.req("POST", "/v1/calendar/events", {
        "title": "周会E2E", "start": "2026-12-24T09:00:00+00:00",
        "end": "2026-12-24T10:00:00+00:00"})
    ok_seed = check("排期", "calendar_event_seed", st == 201,
                    f"status={st} ev={str(ev)[:160]}")
    st, cf = cli.req("POST", "/v1/office/scheduling/conflicts", {
        "space_id": sid_a, "start": "2026-12-24T09:30:00+00:00",
        "end": "2026-12-24T11:00:00+00:00"})
    titles = [c.get("title") for c in (dig(cf, "conflicts") or [])]
    ok = check("排期", "conflict_found_real_event",
               st == 200 and "周会E2E" in titles,
               f"status={st} titles={titles}")
    st, fs = cli.req("POST", "/v1/office/scheduling/free-slots", {
        "space_id": sid_a, "window_start": "2026-12-24T09:00:00+00:00",
        "window_end": "2026-12-24T12:00:00+00:00",
        "duration_minutes": 60})
    slots = dig(fs, "slots") or []
    ok2 = check("排期", "free_slot_after_event",
                st == 200 and bool(slots)
                and slots[0]["start"].startswith("2026-12-24T10:00"),
                f"status={st} slots={slots[:2]}")
    st, _ = cli.req("POST", "/v1/office/scheduling/conflicts", {
        "space_id": sid_a, "start": "2026-12-24T09:30:00",
        "end": "2026-12-24T10:30:00"})
    ok3 = check("排期", "naive_time_rejected", st == 422, f"status={st}")
    verdict("排期", "E2E通过" if ok_seed and ok and ok2 and ok3 else "缺陷")

    # --- 会议纪要对齐 ---
    st, mm = cli.req("POST", "/v1/office/meeting-minutes/align", {
        "space_id": sid_a, "title": "周会", "date": "2026-12-24",
        "segments": [{"start": 0, "end": 5, "text": "开始吧"},
                     {"start": 6, "end": 9, "text": "好的"}],
        "turns": [{"start": 0, "end": 6, "speaker": "A"}],
        "speaker_names": {"A": "王五"}})
    tr = dig(mm, "transcript") or []
    ok = check("会议纪要", "align_known_and_unknown_speaker",
               st == 200 and len(tr) == 2
               and tr[0].get("speaker") == "王五"
               and tr[1].get("speaker") == "未知说话人"
               and dig(mm, "needs_review") is True
               and dig(mm, "minutes_input", "attendees") == ["王五"],
               f"status={st} transcript={str(tr)[:200]}")
    verdict("会议纪要", "E2E通过" if ok else "缺陷")

    # --- 文档评论：真写/跨Space不可见/ resolve/删 ---
    st, dc = cli.req("POST", "/v1/office/doc-comments", {
        "space_id": sid_a, "doc_id": "doc-e2e", "body": "这段要改",
        "anchor": {"page": 2, "quote": "原文"}, "author": "冒充者"})
    created = dig(dc, "comment") or {}
    cid_comment = created.get("id")
    ok = check("文档评论", "create_author_is_principal",
               st == 201 and bool(cid_comment)
               and created.get("author") != "冒充者",
               f"status={st} author={created.get('author')}")
    st, lst_b = cli.req(
        "GET", f"/v1/office/doc-comments?space_id={sid_b}&doc_id=doc-e2e")
    ok2 = check("文档评论", "cross_space_invisible",
                st == 200 and dig(lst_b, "comments") == [],
                f"status={st} count={dig(lst_b, 'count')}")
    st, _ = cli.req("POST", f"/v1/office/doc-comments/{cid_comment}/resolve",
                    {"space_id": sid_b})
    ok3 = check("文档评论", "cross_space_resolve_404", st == 404,
                f"status={st}")
    st, rs = cli.req("POST", f"/v1/office/doc-comments/{cid_comment}/resolve",
                     {"space_id": sid_a})
    ok4 = check("文档评论", "resolve_in_space",
                st == 200 and dig(rs, "comment", "resolved") is True,
                f"status={st}")
    st, dl = cli.req(
        "DELETE",
        f"/v1/office/doc-comments/{cid_comment}?space_id={sid_a}")
    ok5 = check("文档评论", "delete_in_space",
                st == 200 and dig(dl, "deleted") is True, f"status={st}")
    verdict("文档评论",
            "E2E通过" if ok and ok2 and ok3 and ok4 and ok5 else "缺陷")

    # --- 电子签名台账：状态机/不自批/恒False/跨Space ---
    digest = hashlib.sha256(b"contract-e2e").hexdigest()
    st, es = cli.req("POST", "/v1/office/esign", {
        "space_id": sid_a, "title": "服务合同E2E",
        "document_sha256": digest, "signer_name": "李四",
        "signer_contact": "lisi@example.com", "created_by": "冒充者"})
    req_obj = dig(es, "request") or {}
    rid = req_obj.get("id")
    ok = check("电子签名", "create_flags_honest_false",
               st == 201 and bool(rid)
               and req_obj.get("legally_signed") is False
               and req_obj.get("sent_externally") is False
               and req_obj.get("created_by") != "冒充者",
               f"status={st} state={req_obj.get('state') or req_obj.get('status')}")
    st, _ = cli.req("POST", f"/v1/office/esign/{rid}/record-external-send",
                    {"space_id": sid_a})
    ok2 = check("电子签名", "skip_approval_send_rejected", st == 422,
                f"status={st}")
    st, ra = cli.req("POST", f"/v1/office/esign/{rid}/request-approval",
                     {"space_id": sid_a})
    ok3 = check("电子签名", "request_approval_advances", st == 200,
                f"status={st} req={str(dig(ra, 'request'))[:160]}")
    st, self_appr = cli.req(
        "POST", f"/v1/office/esign/{rid}/record-approval",
        {"space_id": sid_a, "approval_ref": "appr-e2e", "approver": "别人"})
    ok4 = check("电子签名", "no_self_approve", st == 422,
                f"status={st} detail={str(self_appr)[:160]}")
    st, lst_b = cli.req("GET", f"/v1/office/esign?space_id={sid_b}")
    ok5 = check("电子签名", "cross_space_invisible",
                st == 200 and dig(lst_b, "requests") == [],
                f"status={st} count={dig(lst_b, 'count')}")
    st, lst_a = cli.req("GET", f"/v1/office/esign?space_id={sid_a}")
    ok6 = check("电子签名", "list_in_space_flags_false",
                st == 200 and dig(lst_a, "count") == 1
                and (dig(lst_a, "requests") or [{}])[0].get(
                    "legally_signed") is False,
                f"status={st} count={dig(lst_a, 'count')}")
    verdict("电子签名",
            "E2E通过(台账状态机;审批完成需第二人,单会话未验;"
            "legally_signed恒False)"
            if ok and ok2 and ok3 and ok4 and ok5 and ok6 else "缺陷")

    # --- 发票识别（字段解析，不假OCR/不自动入账） ---
    st, inv = cli.req("POST", "/v1/office/invoice-fields/parse", {
        "space_id": sid_a,
        "text": "发票号码：12345678\n金额：100.00\n税额：13.00\n"
                "价税合计：113.00\n税率：13%"})
    ok = check("发票识别", "parse_fields_not_booked",
               st == 200 and dig(inv, "invoice_number") == "12345678"
               and dig(inv, "auto_booked") is False
               and dig(inv, "needs_review") is True,
               f"status={st} inv={str(inv)[:220]}")
    st, inv2 = cli.req("POST", "/v1/office/invoice-fields/parse", {
        "space_id": sid_a,
        "text": "发票号码：87654321\n金额：100.00\n税额：13.00\n"
                "价税合计：999.00\n税率：13%"})
    warn = json.dumps(inv2, ensure_ascii=False)
    ok2 = check("发票识别", "tax_total_mismatch_warned_not_fixed",
                st == 200 and dig(inv2, "auto_booked") is False
                and ("warn" in warn or "不一致" in warn
                     or "mismatch" in warn or dig(inv2, "needs_review")),
                f"status={st} inv={str(inv2)[:260]}")
    st, _ = cli.req("POST", "/v1/office/invoice-fields/parse",
                    {"space_id": sid_a, "text": "  "})
    ok3 = check("发票识别", "blank_text_rejected", st == 422,
                f"status={st}")
    verdict("发票识别", "E2E通过" if ok and ok2 and ok3 else "缺陷")

    # --- 名片扫描（字段候选+vCard往返，不入库） ---
    st, card_resp = cli.req("POST", "/v1/office/business-card/parse", {
        "space_id": sid_a,
        "text": "张三\n某某有限公司\n销售经理\n138 0000 1111\n"
                "zhangsan@example.com"})
    card = card_resp if isinstance(card_resp, dict) else {}
    ok = check("名片扫描", "parse_card_not_saved",
               st == 200 and card.get("name") == "张三"
               and card.get("saved") is False,
               f"status={st} card={str(card)[:220]}")
    st, vc = cli.req("POST", "/v1/office/business-card/vcard",
                     {"space_id": sid_a, "card": card})
    vcard = dig(vc, "vcard") or ""
    ok2 = check("名片扫描", "vcard_export_not_saved",
                st == 200 and "FN:张三" in vcard
                and dig(vc, "saved") is False
                and dig(vc, "needs_review") is True,
                f"status={st} vcard={vcard[:160]!r}")
    st, back = cli.req("POST", "/v1/office/business-card/parse-vcard",
                       {"space_id": sid_a, "text": vcard})
    ok3 = check("名片扫描", "vcard_roundtrip",
                st == 200 and dig(back, "name") == "张三"
                and dig(back, "saved") is False,
                f"status={st} back={str(back)[:180]}")
    verdict("名片扫描", "E2E通过" if ok and ok2 and ok3 else "缺陷")

    return _finish(args, root, proc, log)


def _finish(args, root, proc, log):
    try:
        os.killpg(proc.pid, signal.SIGTERM)
    except Exception:
        pass
    try:
        proc.wait(timeout=20)
    except Exception:
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except Exception:
            pass
    log.close()
    passed = sum(1 for r in RESULTS if r["ok"])
    log_tail = ""
    try:
        log_tail = (root / "gateway.log").read_text(
            errors="replace")[-6000:]
    except OSError:
        pass
    if passed < len(RESULTS):
        print("--- gateway log tail ---")
        print(log_tail)
    summary = {"passed": passed, "failed": len(RESULTS) - passed,
               "total": len(RESULTS), "items": ITEMS, "results": RESULTS,
               "data_root": str(root) if args.keep else "(removed)",
               "gateway_log_tail": log_tail}
    print(json.dumps({"passed": passed, "failed": summary["failed"],
                      "total": len(RESULTS), "items": ITEMS},
                     ensure_ascii=False))
    if args.evidence:
        Path(args.evidence).write_text(
            json.dumps(summary, ensure_ascii=False, indent=2),
            encoding="utf-8")
    if not args.keep:
        shutil.rmtree(root, ignore_errors=True)
    return 0 if summary["failed"] == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
