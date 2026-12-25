#!/usr/bin/env python3
"""候选104首批经营/创作/音乐16项逐项 live E2E（2026-12-24，收官簇）。

首批网关/Adapter/UI 入口排队未落地（docs/CANDIDATE-UI-QUEUE），
逐项按实盘分三档不冒充：
- 网关 E2E通过 4：报价单/客户跟进（/v1/external-requests 存量权威）、
  售后工单（/v1/support）、渠道分发（/v1/channels 默认关诚实）。
- 库级真调用通过、网关未接通 8：合同到期提醒/供应商比价/社媒排期/
  批量修图/SEO文章/歌单/版权素材/编曲（MIDI 解析移调）。
- 未建诚实登记 4：短视频剪辑（CAP-10 暂缓、存量 Ken Burns 非剪辑面）、
  直播助手/作曲（生成式权重未集成）/混音（GPL 拒绝嵌入）——
  核网关无假路由冒充。
隔离：临时数据目录+随机端口+双 Space 种子，库级 store 全落临时
目录，不碰生产数据，不填真实 Key，不外发不发布不下单。
用法（cwd=仓库根，python=项目 venv）：
    python scripts/candidate_first16_e2e.py [--evidence out.json] [--keep]
退出码：0=全部通过；1=有失败。
"""
from __future__ import annotations

import argparse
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
sys.path.insert(0, str(REPO))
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
    root = Path(tempfile.mkdtemp(prefix="jarvis-first16-e2e-"))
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
        "JARVIS_EXTERNAL_REQUESTS_STORE": str(data / "external.json"),
        "JARVIS_SUPPORT_TICKETS_FILE": str(data / "tickets.json"),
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
                           {"name": f"首批E2E公司{tag}-{secrets.token_hex(3)}"})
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
    st, _ = cli.req("GET", "/v1/channels", token=None)
    check("权限门", "unauth_channels_rejected", st in (401, 403),
          f"status={st}")
    st, _ = cli.req("GET", "/v1/support/tickets", token=None)
    check("权限门", "unauth_tickets_rejected", st in (401, 403),
          f"status={st}")
    st, _ = cli.req("GET", "/v1/external-requests?space_id=nope-e2e")
    check("权限门", "fake_space_404", st == 404, f"status={st}")

    # --- 报价单：存量 external_requests 网关面真调用 ---
    catalog = [{"sku": "CUSHION-01", "name": "Cushion Foundation",
                "keywords": ["cushion foundation", "cushion"],
                "supplier": "sim-a", "unit_cost": "1.39", "moq": 100,
                "unit": "pc", "flags": []}]
    st, _ = cli.req("PUT", "/v1/external-requests/profile", {
        "space_id": sid_a, "name": "贸易询盘", "catalog": catalog,
        "floor_margin": "0.25", "followup_days": 3})
    ok = check("报价单", "profile_configured", st == 200, f"status={st}")
    st, req = cli.req("POST", "/v1/external-requests", {
        "space_id": sid_a, "source": "paste",
        "raw_text": "From: Alice <alice@example.com>\n"
                    "Please quote cushion foundation 500 pcs."})
    rid = dig(req, "id")
    ok2 = check("报价单", "inquiry_drafted_never_sent",
                st == 201 and dig(req, "status") == "drafted"
                and bool(dig(req, "lines"))
                and dig(req, "sent_at") is None and bool(rid),
                f"status={st} lines={len(dig(req, 'lines') or [])}")
    # 破毛利底线改价后请求发送审批被 409 拦截、不建卡
    st, _ = cli.req("PATCH", f"/v1/external-requests/{rid}/price", {
        "space_id": sid_a, "sku": "CUSHION-01", "unit_price": "1.50"})
    st2, _ = cli.req(
        "POST", f"/v1/external-requests/{rid}/request-send-approval",
        {"space_id": sid_a})
    ok3 = check("报价单", "below_floor_approval_blocked_409",
                st == 200 and st2 == 409, f"statuses={st}/{st2}")
    # 改回底线之上，审批卡真建、只待批不发送
    st, _ = cli.req("PATCH", f"/v1/external-requests/{rid}/price", {
        "space_id": sid_a, "sku": "CUSHION-01", "unit_price": "2.78"})
    st2, req2 = cli.req(
        "POST", f"/v1/external-requests/{rid}/request-send-approval",
        {"space_id": sid_a})
    ok4 = check("报价单", "approval_card_pending_not_sent",
                st == 200 and st2 == 200
                and dig(req2, "status") == "pending_approval"
                and bool(dig(req2, "approval_id"))
                and dig(req2, "sent_at") is None,
                f"statuses={st}/{st2}")
    st, _ = cli.req(
        "GET", f"/v1/external-requests/{rid}?space_id={sid_b}")
    ok5 = check("报价单", "cross_space_404", st == 404, f"status={st}")
    verdict("报价单", "网关E2E通过" if all([ok, ok2, ok3, ok4, ok5])
            else "缺陷")

    # --- 客户跟进：改期真通、跨 Space 拒 ---
    st, req3 = cli.req("POST", f"/v1/external-requests/{rid}/followup",
                       {"space_id": sid_a, "due_in_days": 7})
    due = dig(req3, "followup_due_at")
    ok = check("客户跟进", "reschedule_followup",
               st == 200 and bool(due)
               and due > time.time() + 6 * 86400, f"status={st}")
    st2, _ = cli.req("POST", f"/v1/external-requests/{rid}/followup",
                     {"space_id": sid_b, "due_in_days": 1})
    ok2 = check("客户跟进", "cross_space_reschedule_rejected",
                st2 in (404, 422), f"status={st2}")
    verdict("客户跟进", "网关E2E通过" if ok and ok2 else "缺陷")

    # --- 售后工单：建/列/关/非法转移 ---
    st, b = cli.req("POST", "/v1/support/tickets",
                    {"subject": "售后：破损补发", "body": "500 pcs 中 3 件破损",
                     "category": "after_sales"})
    tid = dig(b, "ticket", "id")
    ok = check("售后工单", "ticket_created_open",
               st == 201 and bool(tid)
               and dig(b, "ticket", "status") == "open", f"status={st}")
    st, b = cli.req("GET", "/v1/support/tickets")
    ok2 = check("售后工单", "ticket_listed",
                st == 200 and any(t.get("id") == tid
                                  for t in dig(b, "tickets") or []),
                f"status={st}")
    st, _ = cli.req("POST", "/v1/support/tickets", {"subject": ""})
    ok3 = check("售后工单", "empty_subject_422", st == 422,
                f"status={st}")
    st, b = cli.req("POST", f"/v1/support/tickets/{tid}/close", {})
    ok4 = check("售后工单", "ticket_closed",
                st == 200 and dig(b, "ticket", "status") == "closed",
                f"status={st}")
    st, _ = cli.req("PATCH", f"/v1/support/tickets/{tid}/status",
                    {"status": "open"})
    ok5 = check("售后工单", "illegal_transition_409", st == 409,
                f"status={st}")
    st, _ = cli.req("GET", "/v1/support/tickets/nope-e2e")
    ok6 = check("售后工单", "unknown_ticket_404", st == 404,
                f"status={st}")
    verdict("售后工单", "网关E2E通过"
            if all([ok, ok2, ok3, ok4, ok5, ok6]) else "缺陷")

    # --- 渠道分发：默认全关、未配凭证启用 409 不假装连上 ---
    st, b = cli.req("GET", "/v1/channels")
    chans = dig(b, "channels") or []
    ok = check("渠道分发", "channels_listed_none_ready_by_default",
               st == 200 and len(chans) >= 2
               and all(c.get("status") != "ready"
                       and c.get("enabled") is False for c in chans),
               f"status={st} n={len(chans)} "
               f"statuses={[c.get('status') for c in chans]}")
    name = chans[0].get("name") if chans else "telegram"
    st2, _ = cli.req("POST", f"/v1/channels/{name}/enable", {})
    ok2 = check("渠道分发", "enable_unconfigured_409_honest",
                st2 == 409, f"channel={name} status={st2}")
    st3, _ = cli.req("POST", "/v1/channels/nope-e2e/enable", {})
    ok3 = check("渠道分发", "unknown_channel_404", st3 == 404,
                f"status={st3}")
    verdict("渠道分发", "网关E2E通过" if ok and ok2 and ok3 else "缺陷")

    # --- 未建四项：网关无假路由冒充（openapi 实盘）---
    st, spec = cli.req("GET", "/openapi.json", token=None)
    paths = list((dig(spec, "paths") or {}).keys())
    fake = [p for p in paths if any(
        k in p for k in ("/music", "/live-stream", "/livestream",
                         "/mixing", "/compose", "/video-edit",
                         "/short-video"))]
    ok = check("未建诚实", "no_fake_gateway_routes",
               st == 200 and fake == [], f"status={st} fake={fake}")
    for item in ("短视频剪辑", "直播助手", "作曲", "混音"):
        verdict(item, "未建诚实登记" if ok else "缺陷")

    # --- 库级八项：真调用、store 全落临时目录 ---
    lib = root / "lib"
    lib.mkdir()

    from src.ai import contract_expiry as ce
    cp = lib / "contract.json"
    c = ce.register_contract(space_id=sid_a, title="供货框架协议",
                             counterparty="Supplier X",
                             expires_on="2027-01-15", lead_days=30, path=cp)
    due = ce.due_contracts(space_id=sid_a, today="2026-12-20", path=cp)
    notes = []
    out = ce.poll_expiries(
        today="2026-12-20",
        notifier=lambda eid, t, b: notes.append(eid) or {"ok": True},
        path=cp)
    out2 = ce.poll_expiries(
        today="2026-12-21",
        notifier=lambda *a: {"ok": True}, path=cp)
    ok = check("合同到期提醒", "due_window_poll_once_no_auto_renew",
               [d["id"] for d in due] == [c["id"]]
               and out == {"due": 1, "notified": 1, "errors": 0}
               and out2["notified"] == 0)
    ok2 = check("合同到期提醒", "cross_space_invisible",
                ce.list_contracts(space_id=sid_b, path=cp) == []
                and ce.get_contract(c["id"], space_id=sid_b,
                                    path=cp) is None)
    verdict("合同到期提醒", "库级通过网关未接通" if ok and ok2 else "缺陷")

    from src.ai import supplier_compare as sc
    sp = lib / "supplier.json"
    sc.record_offer(space_id=sid_a, sku="CUSHION-01", supplier="sup-a",
                    unit_cost="1.39", moq=100, freight_per_unit="0.10",
                    lead_days=15, path=sp)
    sc.record_offer(space_id=sid_a, sku="CUSHION-01", supplier="sup-b",
                    unit_cost="1.20", moq=1000, freight_per_unit="0.05",
                    lead_days=30, path=sp)
    sc.record_offer(space_id=sid_a, sku="CUSHION-01", supplier="sup-c",
                    unit_cost="1.30", moq=100, freight_per_unit="0.02",
                    lead_days=10, path=sp)
    out = sc.compare(space_id=sid_a, sku="CUSHION-01", qty=500, path=sp)
    ok = check("供应商比价", "landed_rank_moq_no_order",
               out["best"]["supplier"] == "sup-c"
               and out["order_placed"] is False
               and {r["supplier"]: r for r in out["rows"]}
               ["sup-b"]["eligible"] is False)
    ok2 = check("供应商比价", "cross_space_empty",
                sc.compare(space_id=sid_b, sku="CUSHION-01", qty=500,
                           path=sp)["rows"] == [])
    verdict("供应商比价", "库级通过网关未接通" if ok and ok2 else "缺陷")

    from src.ai import social_queue as sq
    qp = lib / "social.json"
    d = sq.add_draft(space_id=sid_a, platform="instagram",
                     text="New arrivals are here",
                     scheduled_at="2026-12-25T09:00:00+08:00", path=qp)
    due = sq.due_drafts(space_id=sid_a, now="2026-12-26T00:00:00+08:00",
                        path=qp)
    payload = sq.request_publish(space_id=sid_a, draft_id=d["id"], path=qp)
    ok = check("社媒排期", "schedule_due_approval_gate_no_publish_path",
               [x["id"] for x in due] == [d["id"]]
               and payload["requires_approval"] is True
               and sq.list_drafts(space_id=sid_a, path=qp)[0]["status"]
               == "pending_approval"
               and not hasattr(sq, "publish"))
    ok2 = check("社媒排期", "cross_space_invisible",
                sq.list_drafts(space_id=sid_b, path=qp) == [])
    verdict("社媒排期", "库级通过网关未接通" if ok and ok2 else "缺陷")

    from PIL import Image
    from src.ai import image_batch as ib

    def _png(w, h):
        buf = io.BytesIO()
        Image.new("RGB", (w, h), (200, 30, 30)).save(buf, format="PNG")
        return buf.getvalue()

    out = ib.convert_batch(
        space_id=sid_a,
        images=[{"name": "a.png", "data": _png(800, 400)},
                {"name": "bad.png", "data": b"not an image"}],
        target_format="JPEG", max_width=400, max_height=400)
    ok = check("批量修图", "convert_resize_fail_closed_per_item",
               out["ok"] == 1 and out["failed"] == 1
               and (out["results"][0]["width"],
                    out["results"][0]["height"]) == (400, 200)
               and bool(out["results"][1]["error"]))
    try:
        ib.convert_batch(space_id="", images=[], target_format="PNG")
        ok2 = False
    except ib.ImageBatchError:
        ok2 = True
    ok2 = check("批量修图", "empty_space_rejected", ok2)
    verdict("批量修图", "库级通过网关未接通" if ok and ok2 else "缺陷")

    from src.ai import seo_check as seo
    ep = lib / "seo.json"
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
    r = seo.analyze(space_id=sid_a, title="Wholesale Skincare Guide",
                    body=body, keywords=["wholesale skincare"],
                    meta_description="A practical wholesale guide.",
                    path=ep)
    ok = check("SEO文章", "structure_density_no_ranking_claim",
               r["headings"]["h1"] == 1 and r["word_count"] > 40
               and r["keywords"][0]["count"] >= 3
               and 0 <= r["score"] <= 100)
    ok2 = check("SEO文章", "reports_space_isolated",
                len(seo.list_reports(space_id=sid_a, path=ep)) == 1
                and seo.list_reports(space_id=sid_b, path=ep) == [])
    verdict("SEO文章", "库级通过网关未接通" if ok and ok2 else "缺陷")

    from src.music.metadata import parse_audio_metadata
    from src.music.midi import MidiError, parse_midi, transpose_midi
    from src.music.playlists import PlaylistStore
    store = PlaylistStore(lib / "music.db")
    pl = store.create_playlist(sid_a, "晨间歌单")
    track = store.add_track(
        sid_a, pl.id, title="Song One", artist="Artist",
        duration_seconds=187.5, source_path="/music/one.wav",
        license_note="CC-BY-4.0")
    ok = check("歌单", "playlist_track_roundtrip",
               [p.id for p in store.list_playlists(sid_a)] == [pl.id]
               and [t.title for t in store.list_tracks(sid_a, pl.id)]
               == ["Song One"])
    ok2 = check("歌单", "cross_space_invisible_undeletable",
                store.list_playlists(sid_b) == []
                and store.get_playlist(sid_b, pl.id) is None
                and store.delete_playlist(sid_b, pl.id) is False)
    verdict("歌单", "库级通过网关未接通" if ok and ok2 else "缺陷")

    wav_path = lib / "tone.wav"
    with wave.open(str(wav_path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(44100)
        wf.writeframes(b"\x00\x00\x00\x00" * 44100)
    meta = parse_audio_metadata(wav_path)
    ok = check("版权素材", "license_note_kept_with_track",
               track.license_note == "CC-BY-4.0"
               and store.list_tracks(sid_a, pl.id)[0].license_note
               == "CC-BY-4.0")
    ok2 = check("版权素材", "wav_metadata_readonly_parse",
                meta.format == "wav" and meta.channels == 2
                and meta.sample_rate == 44100
                and abs(meta.duration_seconds - 1.0) < 0.01)
    verdict("版权素材", "库级通过网关未接通" if ok and ok2 else "缺陷")

    def _vlq(v):
        out = [v & 0x7F]
        v >>= 7
        while v:
            out.append((v & 0x7F) | 0x80)
            v >>= 7
        return bytes(reversed(out))

    def _track(events):
        return b"MTrk" + struct.pack(">I", len(events)) + events

    midi = (b"MThd" + struct.pack(">IHHH", 6, 1, 2, 480)
            + _track(b"\x00\xff\x51\x03\x07\xa1\x20\x00\xff\x2f\x00")
            + _track(b"\x00\x90\x3c\x64" + _vlq(480) + b"\x40\x64"
                     + _vlq(480) + b"\x80\x3c\x40\x00\x40\x40"
                     + b"\x00\xff\x2f\x00"))
    info = parse_midi(midi)
    shifted = parse_midi(transpose_midi(midi, 12))
    ok = check("编曲", "midi_parse_stats_transpose",
               info.note_count == 2 and info.pitch_min == 60
               and info.pitch_max == 64
               and [n.pitch for n in shifted.notes] == [72, 76])
    try:
        parse_midi(b"not a midi file at all")
        ok2 = False
    except MidiError:
        ok2 = True
    ok2 = check("编曲", "garbage_midi_rejected", ok2)
    verdict("编曲", "库级通过网关未接通" if ok and ok2 else "缺陷")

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
