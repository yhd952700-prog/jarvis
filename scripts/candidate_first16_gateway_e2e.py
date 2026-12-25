#!/usr/bin/env python3
"""候选首批 8 项网关面 live E2E（2026-12-24，A 片）。

合同到期提醒/供应商比价/社媒排期/批量修图/SEO文章/歌单/
版权素材/编曲经 /v1/biz/* 真网关逐项验证：Space 隔离、
401/404/422 负例、诚实字段（order_placed 恒 False、社媒只
生成审批载荷无 publish、SEO 不冒充排名、版权不判定清白、
移调不冒充作曲）；未建四项（短视频/直播/作曲/混音）核
openapi 无假路由。隔离：临时数据目录+随机端口+双 Space
种子，各 store 经环境变量落临时目录，不碰生产数据，
不填真实 Key，不外发不发布不下单。
用法（cwd=仓库根，python=项目 venv）：
    python scripts/candidate_first16_gateway_e2e.py [--evidence out.json]
退出码：0=全部通过；1=有失败。
"""
from __future__ import annotations

import argparse
import base64
import io
import json
import os
import secrets
import shutil
import signal
import socket
import struct
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
import wave
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RESULTS = []
ITEMS = {}


def check(item, name, ok, detail=""):
    RESULTS.append({"item": item, "name": name, "ok": bool(ok),
                    "detail": str(detail)[:600]})
    print(f"[{'PASS' if ok else 'FAIL'}] {item} {name} {detail}",
          flush=True)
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

    def req(self, method, path, body=None, token="__default__",
            timeout=120):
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


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--evidence", default="")
    ap.add_argument("--keep", action="store_true")
    ap.add_argument("--boot-timeout", type=float, default=600)
    args = ap.parse_args()
    root = Path(tempfile.mkdtemp(prefix="jarvis-first16-gw-e2e-"))
    data, ws = root / "data", root / "ws"
    data.mkdir()
    ws.mkdir()
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    env = dict(os.environ)
    env.update({
        "APP_ENV": "development", "HOST": "127.0.0.1",
        "PORT": str(port), "LOG_LEVEL": "warning", "TMPDIR": "/tmp",
        "JARVIS_DATA_DIR": str(data), "JARVIS_WORKSPACE_ROOT": str(ws),
        "JARVIS_PORT_AUTO_SWITCH": "0",
        "JARVIS_HUMAN_IDENTITIES_BACKEND": "file",
        "JARVIS_HUMAN_IDENTITIES_FILE": str(data / "human.json"),
        "JARVIS_HUMAN_IDENTITIES_INTEGRITY_KEY": secrets.token_hex(32),
        "JARVIS_AUTH_SECRETS_FILE": str(data / "auth_secrets.json"),
        "JARVIS_MODEL_CONFIG_DB": str(data / "model_registry.sqlite3"),
        "JARVIS_MODEL_CONFIG_KEY_FILE": str(data / "model_key.bin"),
        "CONVERSATION_DB_PATH": str(data / "conversation.sqlite3"),
        "PERSONAL_CONTEXT_DB_PATH": str(data / "personal.sqlite3"),
        "JARVIS_KNOWLEDGE_DB": str(data / "knowledge.sqlite3"),
        "AUDIT_DB_PATH": str(data / "audit.sqlite3"),
        "JARVIS_JWT_REVOCATION_DB": str(data / "revocations.sqlite3"),
        "JARVIS_PERMISSION_CENTER_DB": str(data / "permission.db"),
        "JARVIS_CONTRACT_EXPIRY_STORE": str(data / "contract.json"),
        "JARVIS_SUPPLIER_OFFERS_STORE": str(data / "supplier.json"),
        "JARVIS_SOCIAL_QUEUE_STORE": str(data / "social.json"),
        "JARVIS_SEO_STORE": str(data / "seo.json"),
        "JARVIS_MUSIC_PLAYLISTS_DB": str(data / "music.db"),
    })
    log_path = root / "gateway.log"
    log = open(log_path, "wb")
    t0 = time.time()
    proc = subprocess.Popen([sys.executable, "-m", "src.gateway"],
                            cwd=str(REPO), env=env, stdout=log,
                            stderr=subprocess.STDOUT,
                            start_new_session=True)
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
            st, body = cli.req("GET", "/v1/health", timeout=5,
                               token=None)
            if st == 200:
                health = body
                break
        except Exception:
            pass
        time.sleep(0.5)
    if not check("harness", "gateway_boot_health", health is not None,
                 f"port={port} boot={round(time.time() - t0, 1)}s "
                 f"exit={proc.poll()}"):
        print(log_path.read_text(errors="replace")[-3000:])
        return _finish(args, root, proc, log)

    st, sess = cli.req("POST", "/v1/auth/local-session", {}, token=None)
    cli.token = (dig(sess, "token") or dig(sess, "access_token")
                 or dig(sess, "session", "token"))
    check("harness", "local_session", st == 200 and bool(cli.token),
          f"status={st}")

    spaces = {}
    for tag in ("A", "B"):
        st, comp = cli.req(
            "POST", "/v1/companies",
            {"name": f"首批网关E2E公司{tag}-{secrets.token_hex(3)}"})
        cid = dig(comp, "company", "company_id")
        st2, sp = cli.req("GET", f"/v1/companies/{cid}/space") \
            if cid else (0, {})
        sid = dig(sp, "space", "space_id") or dig(
            comp, "company", "space_id")
        spaces[tag] = (cid, sid)
        check("harness", f"create_space_{tag}",
              st == 201 and bool(cid) and bool(sid), f"space={sid}")
    sid_a, sid_b = spaces["A"][1], spaces["B"][1]

    # --- 权限负例：无令牌 401、假 Space 404 ---
    st, _ = cli.req("GET", f"/v1/biz/contracts?space_id={sid_a}",
                    token=None)
    check("权限门", "unauth_contracts_rejected", st in (401, 403),
          f"status={st}")
    st, _ = cli.req("POST", "/v1/biz/supplier-compare",
                    {"space_id": sid_a, "sku": "X", "qty": 1},
                    token=None)
    check("权限门", "unauth_compare_rejected", st in (401, 403),
          f"status={st}")
    st, _ = cli.req("GET", "/v1/biz/contracts?space_id=nope-e2e")
    check("权限门", "fake_space_404", st == 404, f"status={st}")

    # --- 合同到期提醒 ---
    st, b = cli.req("POST", "/v1/biz/contracts", {
        "space_id": sid_a, "title": "供货框架协议",
        "counterparty": "Supplier X", "expires_on": "2027-01-15",
        "lead_days": 30})
    cid = dig(b, "contract", "id")
    ok = check("合同到期提醒", "registered_no_auto_renew",
               st == 201 and bool(cid)
               and dig(b, "auto_renewed") is False
               and dig(b, "sent_externally") is False,
               f"status={st}")
    st, b = cli.req(
        "GET", f"/v1/biz/contracts/due?space_id={sid_a}"
               "&today=2026-12-20")
    ok2 = check("合同到期提醒", "due_window_listed",
                st == 200
                and [c["id"] for c in dig(b, "contracts") or []]
                == [cid], f"status={st}")
    st, _ = cli.req("GET", f"/v1/biz/contracts/{cid}?space_id={sid_b}")
    st2, b2 = cli.req("GET", f"/v1/biz/contracts?space_id={sid_b}")
    ok3 = check("合同到期提醒", "cross_space_invisible_404",
                st == 404 and dig(b2, "contracts") == [],
                f"statuses={st}/{st2}")
    st, _ = cli.req("POST", "/v1/biz/contracts", {
        "space_id": sid_a, "title": "坏日期", "expires_on": "2027-13-40"})
    ok4 = check("合同到期提醒", "bad_date_422", st == 422,
                f"status={st}")
    verdict("合同到期提醒", "网关E2E通过"
            if all([ok, ok2, ok3, ok4]) else "缺陷")

    # --- 供应商比价 ---
    oks = []
    for supplier, cost, moq, freight in (
            ("sup-a", "1.39", 100, "0.10"),
            ("sup-b", "1.20", 1000, "0.05"),
            ("sup-c", "1.30", 100, "0.02")):
        st, b = cli.req("POST", "/v1/biz/supplier-offers", {
            "space_id": sid_a, "sku": "CUSHION-01",
            "supplier": supplier, "unit_cost": cost, "moq": moq,
            "freight_per_unit": freight})
        oks.append(st == 201 and dig(b, "order_placed") is False)
    st, b = cli.req("POST", "/v1/biz/supplier-compare", {
        "space_id": sid_a, "sku": "CUSHION-01", "qty": 500})
    rows = {r["supplier"]: r for r in dig(b, "rows") or []}
    ok = check("供应商比价", "landed_rank_moq_no_order",
               all(oks) and st == 200
               and dig(b, "best", "supplier") == "sup-c"
               and dig(b, "order_placed") is False
               and rows.get("sup-b", {}).get("eligible") is False,
               f"status={st}")
    st, b = cli.req("POST", "/v1/biz/supplier-compare", {
        "space_id": sid_b, "sku": "CUSHION-01", "qty": 500})
    ok2 = check("供应商比价", "cross_space_empty",
                st == 200 and dig(b, "rows") == [], f"status={st}")
    st, _ = cli.req("POST", "/v1/biz/supplier-compare", {
        "space_id": sid_a, "sku": "CUSHION-01", "qty": 0})
    ok3 = check("供应商比价", "bad_qty_422", st == 422, f"status={st}")
    verdict("供应商比价", "网关E2E通过"
            if all([ok, ok2, ok3]) else "缺陷")

    # --- 社媒排期：只生成审批载荷，无 publish ---
    st, b = cli.req("POST", "/v1/biz/social-drafts", {
        "space_id": sid_a, "platform": "instagram",
        "text": "New arrivals are here",
        "scheduled_at": "2026-12-25T09:00:00+08:00"})
    did = dig(b, "draft", "id")
    ok = check("社媒排期", "draft_scheduled_not_published",
               st == 201 and bool(did)
               and dig(b, "published") is False, f"status={st}")
    st, b = cli.req(
        "GET", f"/v1/biz/social-drafts/due?space_id={sid_a}"
               "&now=2026-12-26T00%3A00%3A00%2B08%3A00")
    ok2 = check("社媒排期", "due_lists_pending_approval_only",
                st == 200
                and [d["id"] for d in dig(b, "drafts") or []] == [did]
                and dig(b, "published") is False, f"status={st}")
    st, b = cli.req(
        "POST", f"/v1/biz/social-drafts/{did}/request-publish",
        {"space_id": sid_a})
    ok3 = check("社媒排期", "approval_payload_only",
                st == 200 and dig(b, "requires_approval") is True
                and dig(b, "published") is False, f"status={st}")
    st, _ = cli.req("POST", f"/v1/biz/social-drafts/{did}/publish",
                    {"space_id": sid_a})
    st2, b2 = cli.req("GET", f"/v1/biz/social-drafts?space_id={sid_b}")
    ok4 = check("社媒排期", "no_publish_route_cross_space_empty",
                st == 404 and dig(b2, "drafts") == [],
                f"statuses={st}/{st2}")
    verdict("社媒排期", "网关E2E通过"
            if all([ok, ok2, ok3, ok4]) else "缺陷")

    # --- 批量修图 ---
    from PIL import Image

    buf = io.BytesIO()
    Image.new("RGB", (800, 400), (200, 30, 30)).save(buf, format="PNG")
    png_b64 = base64.b64encode(buf.getvalue()).decode()
    st, b = cli.req("POST", "/v1/biz/image-batch/convert", {
        "space_id": sid_a,
        "images": [{"name": "a.png", "data_b64": png_b64},
                   {"name": "bad.png",
                    "data_b64": base64.b64encode(b"junk").decode()}],
        "target_format": "JPEG", "max_width": 400, "max_height": 400})
    first = (dig(b, "results") or [{}])[0]
    ok = check("批量修图", "convert_resize_fail_closed_unsaved",
               st == 200 and dig(b, "ok") == 1
               and dig(b, "failed") == 1
               and dig(b, "saved") is False
               and (first.get("width"), first.get("height"))
               == (400, 200), f"status={st}")
    st, _ = cli.req("POST", "/v1/biz/image-batch/convert", {
        "space_id": sid_a, "images": [], "target_format": "TIFF"})
    ok2 = check("批量修图", "bad_format_422", st == 422,
                f"status={st}")
    verdict("批量修图", "网关E2E通过" if ok and ok2 else "缺陷")

    # --- SEO 文章 ---
    body = ("# Wholesale Skincare Guide\n\n"
            "Wholesale skincare sourcing helps buyers compare quality "
            "and price. A clear guide explains minimum orders, lead "
            "times and packaging. Buyers also check certificates "
            "before they place a first order.\n\n"
            "## Choosing a Supplier\n\n"
            "Compare samples from several suppliers. Ask about "
            "private label options and shipping terms. Wholesale "
            "skincare margins depend on repeat orders and steady "
            "quality control.\n")
    st, b = cli.req("POST", "/v1/biz/seo/analyze", {
        "space_id": sid_a, "title": "Wholesale Skincare Guide",
        "body": body, "keywords": ["wholesale skincare"],
        "meta_description": "A practical wholesale guide."})
    ok = check("SEO文章", "structure_density_no_ranking_claim",
               st == 200 and dig(b, "ranking_claim") is False
               and dig(b, "report", "headings", "h1") == 1
               and (dig(b, "report", "keywords") or [{}])[0]
               .get("count", 0) >= 3, f"status={st}")
    st, b = cli.req("GET", f"/v1/biz/seo/reports?space_id={sid_b}")
    ok2 = check("SEO文章", "reports_space_isolated",
                st == 200 and dig(b, "reports") == [], f"status={st}")
    verdict("SEO文章", "网关E2E通过" if ok and ok2 else "缺陷")

    # --- 歌单 + 版权素材 ---
    st, b = cli.req("POST", "/v1/biz/playlists", {
        "space_id": sid_a, "name": "晨间歌单"})
    pid = dig(b, "playlist", "id")
    ok = check("歌单", "playlist_created", st == 201 and bool(pid),
               f"status={st}")
    st, b = cli.req("POST", f"/v1/biz/playlists/{pid}/tracks", {
        "space_id": sid_a, "title": "Song One", "artist": "Artist",
        "duration_seconds": 187.5, "source_path": "/music/one.wav",
        "license_note": "CC-BY-4.0"})
    ok2 = check("版权素材", "license_note_kept_not_cleared",
                st == 201
                and dig(b, "track", "license_note") == "CC-BY-4.0"
                and dig(b, "copyright_cleared") is False,
                f"status={st}")
    st, b = cli.req("GET", f"/v1/biz/playlists/{pid}?space_id={sid_a}")
    ok3 = check("歌单", "track_roundtrip",
                st == 200
                and [t["title"] for t in dig(b, "tracks") or []]
                == ["Song One"], f"status={st}")
    st, _ = cli.req("GET", f"/v1/biz/playlists/{pid}?space_id={sid_b}")
    st2, _ = cli.req("DELETE",
                     f"/v1/biz/playlists/{pid}?space_id={sid_b}")
    ok4 = check("歌单", "cross_space_invisible_undeletable",
                st == 404 and st2 == 404, f"statuses={st}/{st2}")
    verdict("歌单", "网关E2E通过"
            if all([ok, ok3, ok4]) else "缺陷")

    wav_buf = io.BytesIO()
    with wave.open(wav_buf, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(44100)
        wf.writeframes(b"\x00\x00\x00\x00" * 44100)
    st, b = cli.req("POST", "/v1/biz/audio-metadata/parse", {
        "space_id": sid_a, "filename": "tone.wav",
        "data_b64": base64.b64encode(wav_buf.getvalue()).decode(),
        "license_note": "CC-BY-4.0"})
    ok5 = check("版权素材", "wav_metadata_readonly_parse",
                st == 200 and dig(b, "metadata", "format") == "wav"
                and dig(b, "metadata", "channels") == 2
                and dig(b, "copyright_cleared") is False
                and dig(b, "saved") is False, f"status={st}")
    st, _ = cli.req("POST", "/v1/biz/audio-metadata/parse", {
        "space_id": sid_a, "filename": "x.flac",
        "data_b64": base64.b64encode(b"junk").decode()})
    ok6 = check("版权素材", "unsupported_format_422", st == 422,
                f"status={st}")
    verdict("版权素材", "网关E2E通过"
            if all([ok2, ok5, ok6]) else "缺陷")

    # --- 编曲（MIDI 解析/移调，不冒充作曲）---
    def vlq(v):
        out = [v & 0x7F]
        v >>= 7
        while v:
            out.append((v & 0x7F) | 0x80)
            v >>= 7
        return bytes(reversed(out))

    def track(events):
        return b"MTrk" + struct.pack(">I", len(events)) + events

    midi = (b"MThd" + struct.pack(">IHHH", 6, 1, 2, 480)
            + track(b"\x00\xff\x51\x03\x07\xa1\x20\x00\xff\x2f\x00")
            + track(b"\x00\x90\x3c\x64" + vlq(480) + b"\x40\x64"
                    + vlq(480) + b"\x80\x3c\x40\x00\x40\x40"
                    + b"\x00\xff\x2f\x00"))
    midi_b64 = base64.b64encode(midi).decode()
    st, b = cli.req("POST", "/v1/biz/midi/parse", {
        "space_id": sid_a, "data_b64": midi_b64})
    ok = check("编曲", "midi_parse_stats",
               st == 200 and dig(b, "note_count") == 2
               and dig(b, "pitch_min") == 60
               and dig(b, "pitch_max") == 64
               and dig(b, "generated_composition") is False,
               f"status={st}")
    st, b = cli.req("POST", "/v1/biz/midi/transpose", {
        "space_id": sid_a, "data_b64": midi_b64, "semitones": 12})
    ok2 = check("编曲", "midi_transpose",
                st == 200
                and [n["pitch"] for n in dig(b, "notes") or []]
                == [72, 76], f"status={st}")
    st, _ = cli.req("POST", "/v1/biz/midi/parse", {
        "space_id": sid_a,
        "data_b64": base64.b64encode(b"not a midi file").decode()})
    ok3 = check("编曲", "garbage_midi_422", st == 422, f"status={st}")
    verdict("编曲", "网关E2E通过"
            if all([ok, ok2, ok3]) else "缺陷")

    # --- 未建四项：openapi 无假路由 ---
    st, spec = cli.req("GET", "/openapi.json", token=None)
    paths = list((dig(spec, "paths") or {}).keys())
    fake = [p for p in paths if any(
        k in p for k in ("/music", "/live-stream", "/livestream",
                         "/mixing", "/compose", "/video-edit",
                         "/short-video"))]
    biz = sorted(p for p in paths if p.startswith("/v1/biz/"))
    ok = check("未建诚实", "no_fake_gateway_routes",
               st == 200 and fake == [] and len(biz) >= 15,
               f"status={st} fake={fake} biz_routes={len(biz)}")
    for item in ("短视频剪辑", "直播助手", "作曲", "混音"):
        verdict(item, "未建诚实登记" if ok else "缺陷")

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
               "total": len(RESULTS), "items": ITEMS,
               "results": RESULTS,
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
