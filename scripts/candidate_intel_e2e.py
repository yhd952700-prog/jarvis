#!/usr/bin/env python3
"""候选104智能簇逐项 live E2E（2026-12-24）：真起隔离网关逐项真调用。

智能20 全部网关面 /v1/intelligence/* 真调用（确定性薄层，不假装
模型/预测/因果/世界模型）：预测决策/自动纠错/因果推理/世界模型
模拟/自我评估/任务规划/反思复盘/经验沉淀/个性化推荐/意图识别/
情绪识别/多模态理解/知识图谱推理/主动澄清/冲突检测/方案评分
排序/风险预测/机会发现/自动摘要/长期记忆整理。auto_applied 恒
False、executed/effect_estimate/probability 不编造、记忆只 dry-run
如实核。隔离：临时数据目录+随机端口+双 Space 种子，不碰生产
数据，不填真实 Key，不外发。
用法（cwd=仓库根，python=项目 venv）：
    python scripts/candidate_intel_e2e.py [--evidence out.json] [--keep]
退出码：0=全部通过；1=有失败。
"""
from __future__ import annotations

import argparse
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
    root = Path(tempfile.mkdtemp(prefix="jarvis-intel-e2e-"))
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
                           {"name": f"智能E2E公司{tag}-{secrets.token_hex(3)}"})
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

    def post(path, payload, space=sid_a):
        body = {"space_id": space}
        body.update(payload)
        return cli.req("POST", path, body)

    def na(body):
        return isinstance(body, dict) and body.get("auto_applied") is False

    # --- 权限负例 ---
    st, _ = cli.req("GET", f"/v1/intelligence/overview?space_id={sid_a}",
                    token=None)
    check("权限门", "unauth_overview_rejected", st in (401, 403),
          f"status={st}")
    st, _ = cli.req("POST", "/v1/intelligence/intent/gate",
                    {"space_id": sid_a, "text": "发送"}, token=None)
    check("权限门", "unauth_intent_rejected", st in (401, 403),
          f"status={st}")
    st, _ = cli.req("GET", "/v1/intelligence/overview?space_id=nope-e2e")
    check("权限门", "fake_space_404", st == 404, f"status={st}")

    # --- 总览：20 能力登记 + 诚实模式 ---
    st, ov = cli.req("GET", f"/v1/intelligence/overview?space_id={sid_a}")
    check("总览", "overview_20_honest_mode",
          st == 200 and len(dig(ov, "capabilities") or []) == 20
          and dig(ov, "mode") == "deterministic_thin_slice_no_model_claim"
          and dig(ov, "executed") is False
          and dig(ov, "memory_dry_run_only") is True
          and dig(ov, "experience_persisted") is False and na(ov),
          f"status={st}")

    # --- 预测决策：样本不足不 ready、恒审批、不执行 ---
    st, b = post("/v1/intelligence/decision/forecast-gate", {
        "sample_count": 3, "forecast": {"confidence": 0.9, "basis": "sales"},
        "action_kind": "order"})
    ok = check("预测决策", "insufficient_not_ready_approval_no_execute",
               st == 200 and dig(b, "decision_ready") is False
               and "insufficient_samples" in (dig(b, "reasons") or [])
               and dig(b, "executed") is False
               and dig(b, "approval_required") is True and na(b),
               f"status={st}")
    st2, _ = post("/v1/intelligence/decision/forecast-gate", {
        "sample_count": 20, "forecast": {"confidence": 2, "basis": "x"},
        "action_kind": "read"})
    ok2 = check("预测决策", "invalid_confidence_422", st2 == 422,
                f"status={st2}")
    verdict("预测决策", "E2E通过" if ok and ok2 else "缺陷")

    # --- 方案评分排序：跨 Space 丢弃、只建议 ---
    st, b = post("/v1/intelligence/decision/score-options", {
        "options": [
            {"id": "A", "evidence_ref": "e1", "scores": {"cost": 8}},
            {"id": "B", "evidence_ref": "e2", "scores": {"cost": 5}},
            {"id": "X", "evidence_ref": "e3", "scores": {"cost": 10},
             "space_id": sid_b}],
        "weights": {"cost": 1}})
    ok = check("方案评分排序", "rank_cross_space_dropped_advise_only",
               st == 200 and dig(b, "recommendation") == "A"
               and dig(b, "dropped_cross_space") == 1
               and dig(b, "decided_by_hughes") is False and na(b),
               f"status={st}")
    st2, _ = post("/v1/intelligence/decision/score-options",
                  {"options": [], "weights": {}})
    ok2 = check("方案评分排序", "empty_options_422", st2 == 422,
                f"status={st2}")
    verdict("方案评分排序", "E2E通过" if ok and ok2 else "缺陷")

    # --- 风险预测：信号触发、不编概率、不自动处置 ---
    st, b = post("/v1/intelligence/decision/risk-signals", {"signals": [
        {"name": "stock", "value": 3, "threshold": 5,
         "direction": "below", "samples": 2}]})
    ok = check("风险预测", "alert_no_fabricated_probability",
               st == 200 and dig(b, "alerts") == ["stock"]
               and dig(b, "signals", ) is not None
               and (b.get("signals") or [{}])[0].get("probability") is None
               and dig(b, "auto_action_taken") is False and na(b),
               f"status={st}")
    verdict("风险预测", "E2E通过" if ok else "缺陷")

    # --- 机会发现：来源必填、不联系任何人 ---
    st, b = post("/v1/intelligence/decision/opportunity-cards", {
        "now": "2026-12-24T00:00:00+00:00", "signals": [
            {"title": "新需求", "source": "rss",
             "observed_at": "2026-12-23T00:00:00+00:00", "relevance": 2},
            {"title": "无来源", "observed_at": "2026-12-23"}]})
    ok = check("机会发现", "source_required_no_contact",
               st == 200 and len(dig(b, "cards") or []) == 1
               and dig(b, "rejected") == 1
               and dig(b, "contacted_anyone") is False and na(b),
               f"status={st}")
    verdict("机会发现", "E2E通过" if ok else "缺陷")

    # --- 自动纠错：敏感动作永不自动重试 ---
    st, b = post("/v1/intelligence/correction/retry-gate", {
        "action_kind": "send", "attempts": [{"failure_class": "timeout"}]})
    ok = check("自动纠错", "sensitive_no_auto_retry",
               st == 200
               and dig(b, "verdict") == "approval_required_no_auto_retry"
               and dig(b, "auto_retry") is False and na(b), f"status={st}")
    verdict("自动纠错", "E2E通过" if ok else "缺陷")

    # --- 反思复盘：结构不完整不进记忆 ---
    st, b = post("/v1/intelligence/correction/postmortem-check",
                 {"record": {"root_cause": "x"}})
    ok = check("反思复盘", "incomplete_not_entered_memory",
               st == 200 and dig(b, "complete") is False
               and dig(b, "entered_memory") is False and na(b),
               f"status={st}")
    verdict("反思复盘", "E2E通过" if ok else "缺陷")

    # --- 经验沉淀：候选台账、跨 Space 不可见、不持久冒充 ---
    st, b = post("/v1/intelligence/experience", {
        "key": "quote", "text": "先核运费", "evidence_ref": "task-1",
        "scope": "trade"})
    ok = check("经验沉淀", "candidate_not_applied_not_persisted",
               st == 201 and dig(b, "candidate", "status") == "candidate"
               and dig(b, "candidate", "auto_applied") is False
               and dig(b, "persisted") is False and na(b), f"status={st}")
    st2, b2 = cli.req("GET", f"/v1/intelligence/experience?space_id={sid_b}")
    st3, b3 = cli.req("GET", f"/v1/intelligence/experience?space_id={sid_a}")
    ok2 = check("经验沉淀", "cross_space_invisible_own_visible",
                st2 == 200 and dig(b2, "candidates") == []
                and st3 == 200 and len(dig(b3, "candidates") or []) == 1
                and na(b3), f"statuses={st2}/{st3}")
    verdict("经验沉淀", "E2E通过" if ok and ok2 else "缺陷")

    # --- 因果推理：不可识别不编效应 ---
    st, b = post("/v1/intelligence/causal/check", {
        "edges": [["a", "b"]], "treatment": "a", "outcome": "b",
        "confounders_declared": False, "sample_count": 5,
        "refutation_done": False})
    ok = check("因果推理", "not_identifiable_no_effect_fabricated",
               st == 200 and dig(b, "identifiable") is False
               and dig(b, "effect_estimate") is None and na(b),
               f"status={st}")
    verdict("因果推理", "E2E通过" if ok else "缺陷")

    # --- 世界模型模拟：确定性沙盘、不是世界模型 ---
    st, b = post("/v1/intelligence/sandbox/state", {
        "initial": {"stock": 10}, "transitions": [{"deltas": {"stock": -3}}],
        "nonnegative_keys": ["stock"]})
    ok = check("世界模型模拟", "sandbox_deterministic_not_world_model",
               st == 200 and dig(b, "final", "stock") == 7
               and dig(b, "is_world_model") is False and na(b),
               f"status={st}")
    verdict("世界模型模拟", "E2E通过" if ok else "缺陷")

    # --- 自我评估：确定性检查压过 judge ---
    st, b = post("/v1/intelligence/evaluate/verdict", {
        "deterministic_checks": [{"name": "t", "passed": False}],
        "judge_score": 0.99})
    ok = check("自我评估", "deterministic_over_judge",
               st == 200 and dig(b, "verdict") == "fail"
               and dig(b, "judge_is_signal_only") is True and na(b),
               f"status={st}")
    verdict("自我评估", "E2E通过" if ok else "缺陷")

    # --- 任务规划：敏感步须审批不执行；合法计划拓扑序 ---
    st, b = post("/v1/intelligence/plan/validate", {"steps": [
        {"id": "s1", "deps": []},
        {"id": "s2", "deps": ["s1"], "kind": "send"}]})
    ok = check("任务规划", "sensitive_step_invalid_no_execute",
               st == 200 and dig(b, "valid") is False
               and dig(b, "executed") is False and na(b), f"status={st}")
    st2, b2 = post("/v1/intelligence/plan/validate", {"steps": [
        {"id": "b", "deps": ["a"]}, {"id": "a", "deps": []}]})
    order = dig(b2, "order") or dig(b2, "topological_order") or []
    ok2 = check("任务规划", "valid_plan_topological",
                st2 == 200 and dig(b2, "valid") is True
                and list(order) == ["a", "b"] and na(b2),
                f"status={st2} order={order}")
    verdict("任务规划", "E2E通过" if ok and ok2 else "缺陷")

    # --- 主动澄清：高风险缺参提问带选项 ---
    st, b = post("/v1/intelligence/clarify/policy", {
        "missing_params": ["地址"], "risk": "high", "reversible": False})
    ok = check("主动澄清", "high_risk_ask_with_options",
               st == 200
               and dig(b, "action") == "ask_with_options_and_recommendation"
               and na(b), f"status={st}")
    verdict("主动澄清", "E2E通过" if ok else "缺陷")

    # --- 冲突检测：同键异值并列不自动解决 ---
    st, b = post("/v1/intelligence/conflict/scan", {"records": [
        {"key": "price", "value": 1, "source": "A"},
        {"key": "price", "value": 2, "source": "B"}]})
    conf = dig(b, "conflicts") or []
    ok = check("冲突检测", "conflict_listed_not_auto_resolved",
               st == 200 and len(conf) == 1
               and conf[0].get("auto_resolved") is False and na(b),
               f"status={st}")
    verdict("冲突检测", "E2E通过" if ok else "缺陷")

    # --- 个性化推荐：规则冷启动不冒充模型 ---
    st, b = post("/v1/intelligence/recommend/rule", {
        "items": [{"id": "i1", "tags": ["a"], "quality": 5}],
        "preferences": {"a": 2}})
    ok = check("个性化推荐", "rule_cold_start_no_model",
               st == 200 and dig(b, "model_used") is False
               and dig(b, "mode") == "rule_cold_start" and na(b),
               f"status={st}")
    verdict("个性化推荐", "E2E通过" if ok else "缺陷")

    # --- 意图识别：高风险门、不作权限判据 ---
    st, b = post("/v1/intelligence/intent/gate",
                 {"text": "把报告发送给客户"})
    ok = check("意图识别", "send_high_risk_no_permission",
               st == 200 and dig(b, "intent") == "send"
               and dig(b, "high_risk") is True
               and dig(b, "permission_granted") is False and na(b),
               f"status={st}")
    verdict("意图识别", "E2E通过" if ok else "缺陷")

    # --- 情绪识别：拒机主画像、客服分诊不自动回复 ---
    st, _ = post("/v1/intelligence/emotion/triage", {"messages": [
        {"id": "m1", "subject_kind": "owner", "sentiment_score": -0.9}]})
    ok = check("情绪识别", "owner_profile_refused_422", st == 422,
               f"status={st}")
    st2, b2 = post("/v1/intelligence/emotion/triage", {"messages": [
        {"id": "m1", "sentiment_score": -0.9}]})
    queue = dig(b2, "queue") or []
    ok2 = check("情绪识别", "customer_triage_human_first_no_auto_reply",
                st2 == 200 and queue
                and queue[0].get("priority") == "human_first"
                and dig(b2, "auto_replied") is False and na(b2),
                f"status={st2}")
    verdict("情绪识别", "E2E通过" if ok and ok2 else "缺陷")

    # --- 多模态理解：引擎缺失如实标不编造 ---
    st, b = post("/v1/intelligence/multimodal/manifest", {"items": [
        {"modality": "image", "ref": "img-1",
         "engine_status": "unavailable"}]})
    ok = check("多模态理解", "engine_missing_honest_not_fabricated",
               st == 200 and dig(b, "complete") is False
               and dig(b, "fabricated") is False and na(b), f"status={st}")
    verdict("多模态理解", "E2E通过" if ok else "缺陷")

    # --- 知识图谱推理：时序有效、只作投影非第二权威 ---
    st, b = post("/v1/intelligence/graph/path-check", {
        "at_time": "2026-12-24T00:00:00+00:00", "triples": [
            {"subject": "A", "predicate": "works_at", "object": "B",
             "valid_from": "2026-01-01T00:00:00+00:00"},
            {"subject": "A", "predicate": "worked_at", "object": "C",
             "valid_from": "2025-01-01T00:00:00+00:00",
             "valid_to": "2025-12-31T00:00:00+00:00"}]})
    ok = check("知识图谱推理", "temporal_active_only_not_second_authority",
               st == 200 and len(dig(b, "active") or []) == 1
               and dig(b, "second_authority") is False and na(b),
               f"status={st} active={len(dig(b, 'active') or [])}")
    verdict("知识图谱推理", "E2E通过" if ok else "缺陷")

    # --- 自动摘要：抽取式带出处、数字保留、不冒充模型 ---
    st, b = post("/v1/intelligence/summary/extractive", {
        "max_sentences": 1, "sentences": [
            {"text": "销量增长 12%。", "source_ref": "r1"},
            {"text": "天气晴朗。", "source_ref": "r2"}]})
    ok = check("自动摘要", "extractive_source_ref_number_kept",
               st == 200 and dig(b, "model_used") is False
               and bool(dig(b, "source_refs"))
               and "12" in json.dumps(b, ensure_ascii=False) and na(b),
               f"status={st}")
    verdict("自动摘要", "E2E通过" if ok else "缺陷")

    # --- 长期记忆整理：dry-run 去重/过期清单、绝不真删 ---
    st, b = post("/v1/intelligence/memory/consolidation-plan", {
        "now": "2026-12-24T00:00:00+00:00", "entries": [
            {"id": "m1", "text": "同一条"},
            {"id": "m2", "text": "同一条"},
            {"id": "m3", "text": "过期",
             "expires_at": "2026-01-01T00:00:00+00:00"}]})
    ok = check("长期记忆整理", "dry_run_dup_expired_no_delete",
               st == 200 and dig(b, "duplicate_groups") == [["m1", "m2"]]
               and dig(b, "expired_ids") == ["m3"]
               and dig(b, "dry_run") is True
               and dig(b, "deletes_performed") is False
               and dig(b, "approval_required") is True and na(b),
               f"status={st}")
    verdict("长期记忆整理", "E2E通过" if ok else "缺陷")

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
