"""会话分页 + 历史搜索极限基线：1000 会话 / 单会话 500 轮的真实 HTTP 耗时。

不是单元测试，是"会不会卡住用户"的压测：起一台隔离实例（临时数据目录），
按真实键口径 ``jarvis-{principal}-{session}`` 灌入 50 万行，然后测界面真正会发的
请求：

* 会话列表分页 —— ``GET /v1/chat/sessions?limit=50&offset=0/50``；
* 单会话历史分页 —— ``GET /v1/chat/history?session_id=...&limit=200&offset=0/200``；
* 历史搜索 —— ``GET /v1/sessions/search?q=...``（tantivy 优先、
  FTS5 bigram 降级，mode 如实报）；
* 降级路径 —— 单字中文查询必须回退逐行扫描，并明说"搜索变慢"；
* 索引体积 —— ``dbstat`` 统计 ``conversation_fts%`` 页大小。

门槛：首屏/翻页/搜索 p95 < 2 秒。超过即在该行标 SLOW，``--strict`` 时退出码 1。

运行：
    .venv\\Scripts\\python.exe scripts/acceptance/session_scale_baseline.py
    .venv\\Scripts\\python.exe scripts/acceptance/session_scale_baseline.py `
        --sessions 1000 --turns 500 --keep

判红条件（``--strict``，Actions session-scale-baseline 工作流
database-90ba6bd17436）：
* 任一行 p95 >= 2000 ms；
* 搜索 ``mode`` 不是 ``tantivy-bigram``/``fts5-bigram``、
  ``degraded`` 或 ``ready=false``；
* 会话分页 ``count`` 不等于请求的 limit，或 ``total`` 不等于会话数。

现行契约（legacy12）：注册/密码登录已删（脚本内钉 404），主人经
回环 ``POST /v1/auth/local-session`` 直达（principal=owner）；
造数键 ``jarvis-owner-session-XXXX`` 且 ``owner_principal=owner``
与真实 append 落盘同形。tantivy 索引冷建 500k 文档超过 HTTP 120 秒超时（Actions run
53232831512 实测预热搜索 TimeoutError），与 FTS 索引同口径由
脚本进程内预建（``tantivy_build_ms`` 单独记账披露），再发一次
不计时的 HTTP 预热搜索（``search_warmup_ms``）验稳态，计时轮
测稳态 p95——冷建不藏进 p95、也不假装不存在。
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sqlite3
import sys
import time
import urllib.parse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from typing import Any, Callable, Dict, List, Optional, Tuple

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, REPO)

from scripts.acceptance.account_tree_e2e import (  # noqa: E402
    Instance,
    configure_harness,
    request,
)

# Sole connection entry (H census batch 8): the seed writer and the
# index-stats probe go through src.common.sqlite_connection. Seeding
# keeps its single-transaction + synchronous=NORMAL shape; the old
# transient journal_mode=WAL seed accelerator is dropped -- the real
# ConversationStore (and the gateway after it) runs journal DELETE,
# so seeding in WAL only to checkpoint and switch back measured a
# shape production never serves. The gated numbers are the HTTP
# p95s after seeding, not seed_ms.
from src.common.sqlite_connection import (  # noqa: E402
    connect_sqlite,
    connect_sqlite_readonly,
)

SLOW_THRESHOLD_MS = 2000.0
# Rounds sized so p95 is a percentile, not the max: at 5 rounds
# p95 == worst (first-call cold outlier decides), at 20 it is the
# 19th sample (database-90ba6bd17436 run 53239796268: list p50
# 704ms, cold first call 2988ms).
SEARCH_ROUNDS = 20
PAGE_ROUNDS = 20

#: 会话主题：让不同会话命中不同关键词（否则 50 万行全命中，测不出选择性）。
TOPICS = (
    "签合同与预算",
    "客户续约",
    "季度复盘",
    "供应链风险",
    "招聘计划",
    "产品定价",
    "市场投放",
    "数据合规",
)


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _percentile(samples: List[float], ratio: float) -> float:
    if not samples:
        return 0.0
    ordered = sorted(samples)
    index = min(len(ordered) - 1, max(0, math.ceil(ratio * len(ordered)) - 1))
    return ordered[index]


def _timed(fn: Callable[[], Any], rounds: int = PAGE_ROUNDS) -> Dict[str, Any]:
    samples: List[float] = []
    value: Any = None
    for _ in range(rounds):
        started = time.perf_counter()
        value = fn()
        samples.append((time.perf_counter() - started) * 1000)
    return {
        "ms_best": round(min(samples), 1),
        "ms_p50": round(_percentile(samples, 0.50), 1),
        "ms_p95": round(_percentile(samples, 0.95), 1),
        "ms_worst": round(max(samples), 1),
        "rounds": rounds,
        "value": value,
    }


def _payload_bytes(body: Any) -> int:
    return len(json.dumps(body, ensure_ascii=False).encode("utf-8"))


def _seed(db_path: str, principal: str, sessions: int, turns: int) -> Dict[str, Any]:
    """批量灌数据（单事务、NORMAL 同步），并返回体量统计。"""
    from src.ai.conversation_store import ConversationStore

    # 先用真实 store 建表建索引，避免压测脚本自己复制 schema 走样。
    ConversationStore(db_path)
    # Writer entry (batch 8): journal DELETE (the store's own shape),
    # synchronous=NORMAL exactly as before, FK on (conversation_turns
    # carries no FK), same 60s lock patience.
    connection = connect_sqlite(
        db_path, timeout=60, busy_timeout_ms=60000,
        synchronous="NORMAL")
    rows: List[Tuple[str, int, str, str, float, str]] = []
    base_ts = time.time() - sessions * turns
    for s in range(sessions):
        key = f"jarvis-{principal}-session-{s:04d}"
        topic = TOPICS[s % len(TOPICS)]
        for turn in range(1, turns + 1):
            role = "user" if turn % 2 == 1 else "assistant"
            text = (
                f"第 {s:04d} 号会话 第 {turn:03d} 轮：请帮我把季度复盘的要点整理成三条，"
                f"并给出一个可以直接执行的下一步。本会话主题：{topic}。"
                f"（压测占位文本，长度贴近真实消息）"
            )
            rows.append((key, turn, role, text,
                         base_ts + s * turns + turn, principal))
    started = time.perf_counter()
    connection.executemany(
        "INSERT INTO conversation_turns "
        "(principal_id, turn, role, content, created_at, owner_principal) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        rows,
    )
    connection.commit()
    elapsed_ms = (time.perf_counter() - started) * 1000
    # No wal_checkpoint: journal is DELETE, the main file is complete
    # at commit (checkpoint was only folding the old transient WAL).
    totals = connection.execute(
        "SELECT COUNT(*), COUNT(DISTINCT principal_id) FROM conversation_turns"
    ).fetchone()
    size_bytes = os.path.getsize(db_path)
    indexes = [
        row[1]
        for row in connection.execute("PRAGMA index_list('conversation_turns')").fetchall()
    ]
    connection.close()
    return {
        "rows": int(totals[0]),
        "sessions": int(totals[1]),
        "seed_ms": round(elapsed_ms, 1),
        "db_bytes": size_bytes,
        "indexes": indexes,
    }


def _build_index(db_path: str) -> Dict[str, Any]:
    """在脚本进程里把 FTS5 索引建到底（网关预热默认关闭，避免抢 CPU）。"""
    from src.ai.conversation_store import ConversationStore

    store = ConversationStore(db_path)
    started = time.perf_counter()
    status = store.build_search_index()
    elapsed_ms = (time.perf_counter() - started) * 1000
    return {**status, "build_ms": round(elapsed_ms, 1)}


def _build_tantivy(db_path: str, principal: str) -> Dict[str, Any]:
    """进程内预建 tantivy 索引（同 FTS 预建口径）。

    冷建 500k 文档在网关内首次搜索时同步发生会超过 HTTP 超时
    （run 53232831512）；预建走同一 store.search 入口、同一
    指纹，网关随后命中已建索引。耗时单独披露，不进 p95。
    """
    from src.ai.conversation_store import ConversationStore

    store = ConversationStore(db_path)
    started = time.perf_counter()
    result = store.search(
        principal, "复盘", limit=20, offset=0,
        known_principals=[principal])
    elapsed_ms = (time.perf_counter() - started) * 1000
    return {
        "tantivy_build_ms": round(elapsed_ms, 1),
        "tantivy_mode": result.get("mode"),
        "tantivy_total": result.get("total"),
    }


def _index_stats(db_path: str) -> Dict[str, Any]:
    """FTS 索引体积（dbstat 按表名前缀统计页大小）。"""
    # Readonly entry (batch 8), same 60s lock patience. No
    # wal_checkpoint(TRUNCATE): seed + store run journal DELETE, so
    # there is no WAL to fold into the main file before sizing it
    # (and a checkpoint on a mode=ro WAL connection raises disk I/O
    # error -- verified -- so it cannot ride the readonly entry).
    connection = connect_sqlite_readonly(
        db_path, timeout=60, busy_timeout_ms=60000)
    try:
        pages = connection.execute(
            "SELECT COALESCE(SUM(pgsize), 0) FROM dbstat "
            "WHERE name LIKE 'conversation_fts%'"
        ).fetchone()[0]
        index_bytes: Optional[int] = int(pages)
    except sqlite3.Error:
        index_bytes = None
    total_bytes = os.path.getsize(db_path)
    connection.close()
    return {"index_bytes": index_bytes, "db_bytes": total_bytes}


OWNER = "owner"


def _local_session(inst: Instance) -> str:
    """现行唯一入口：回环 local-session 直达主人（legacy12；
    注册/密码登录已删并钉 404，不许靠复活旧面造数）。"""
    for path, payload in (
        ("/v1/accounts/register",
         {"principal": "root1", "password": "x", "display_name": "x"}),
        ("/v1/auth/login", {"principal": OWNER, "secret": "x"}),
    ):
        status, _ = request("POST", inst.base + path, payload)
        if status != 404:
            raise RuntimeError(f"已删路由 {path} 应 404，实得 {status}")
    status, body = request(
        "POST", inst.base + "/v1/auth/local-session",
        {"client": "web"}, headers={"Origin": inst.base},
    )
    token = body.get("access_token") or ""
    if status != 200 or not token or body.get("principal") != OWNER:
        raise RuntimeError(f"local-session 失败：{status} {body}")
    return token


def run(args: argparse.Namespace) -> int:
    root = args.data_root or os.path.join(
        REPO, ".acceptance", "session_scale", datetime.now().strftime("%m%d-%H%M%S")
    )
    # 索引由脚本自己建：网关预热若同时开工会和压测抢 CPU，测出的 p95 不干净。
    os.environ["JARVIS_SEARCH_INDEX_WARMUP"] = "0"
    configure_harness(port_base=args.port_base, data_root=root)
    report: Dict[str, Any] = {
        "started_at": _now_iso(),
        "params": {"sessions": args.sessions, "turns": args.turns},
        "threshold_ms": SLOW_THRESHOLD_MS,
        "rows": [],
        "bottlenecks": [],
        "checks": [],
    }
    inst = Instance("jarvis-scale-")
    try:
        token = _local_session(inst)
        db_path = inst.env["CONVERSATION_DB_PATH"]
        seed = _seed(db_path, OWNER, args.sessions, args.turns)
        report["dataset"] = seed

        index = _build_index(db_path)
        tantivy = _build_tantivy(db_path, OWNER)
        index_stats = _index_stats(db_path)
        report["index"] = {**index, **tantivy, **index_stats}

        auth = {"Authorization": f"Bearer {token}"}

        def get(path: str) -> Tuple[int, Any]:
            return request("GET", inst.base + path, headers=auth)

        # ── 首屏：会话列表只取一页 ────────────────────────────────
        # 冷首呼单独记账披露（页缓存/判定缓存未热），计时轮测稳态，
        # 同 tantivy 冷建口径。
        # Cold-path attribution (database-93f7294584b1): record
        # whether the background chat-stack warmup (store
        # construction) had finished before the first list, so
        # list_warmup_ms can be told apart from a warmup race.
        try:
            _bg_status, _bg_body = get("/v1/startup")
            _bg = _bg_body.get("background") or {}
            _chat_step = next(
                (step for step in _bg.get("steps") or []
                 if "对话链" in str(step.get("name") or "")),
                {})
            report["bg_before_list"] = {
                "status": _bg.get("status"),
                "chat_step_ok": _chat_step.get("ok"),
                "chat_step_ms": _chat_step.get("elapsed_ms"),
                "chat_step_detail": _chat_step.get("detail"),
                "steps": [
                    [step.get("name"), step.get("ok"),
                     step.get("elapsed_ms")]
                    for step in _bg.get("steps") or []],
            }
        except Exception as exc:  # noqa: BLE001 - disclosure only
            report["bg_before_list"] = {"error": str(exc)}
        _warm = time.perf_counter()
        get("/v1/chat/sessions?limit=50&offset=0")
        report["list_warmup_ms"] = round(
            (time.perf_counter() - _warm) * 1000, 1)
        page1 = _timed(lambda: get("/v1/chat/sessions?limit=50&offset=0"))
        page2 = _timed(lambda: get("/v1/chat/sessions?limit=50&offset=50"))
        _, body1 = page1["value"]
        _, body2 = page2["value"]
        page1_count = len(body1.get("sessions") or [])
        page1_total = int(body1.get("total") or 0)
        page1_bytes = _payload_bytes(body1)
        report["checks"].append(
            {
                "name": "会话分页 limit=50",
                "ok": page1_count == min(50, args.sessions)
                and page1_total == args.sessions
                and (
                    args.sessions <= 50
                    or page2["value"][1].get("sessions") != body1.get("sessions")
                ),
                "detail": f"第1页 {page1_count} 条 / 总数 {page1_total} / "
                f"第2页首条 {str((body2.get('sessions') or [''])[0])}",
            }
        )

        # ── 单会话历史：最近一页 + 更早一页 ──────────────────────
        long_session = f"session-{args.sessions - 1:04d}"
        latest = _timed(
            lambda: get(f"/v1/chat/history?session_id={long_session}&limit=200&offset=0")
        )
        older = _timed(
            lambda: get(f"/v1/chat/history?session_id={long_session}&limit=200&offset=200")
        )
        _, latest_body = latest["value"]
        _, older_body = older["value"]
        latest_count = len(latest_body.get("history") or [])
        older_count = len(older_body.get("history") or [])
        # 造数每轮一行（user/assistant 交替），单会话行数 = turns；
        # 旧口径 turns*2 与造数不一致、校验恒假（本批修正）。
        expected_messages = args.turns
        report["checks"].append(
            {
                "name": "历史分页 limit=200",
                "ok": latest_count == min(200, expected_messages)
                and older_count == min(200, max(0, expected_messages - 200))
                and int(latest_body.get("total") or 0) == expected_messages
                and bool(latest_body.get("has_more")) == (expected_messages > 200),
                "detail": f"最新页 {latest_count} 条 / 更早页 {older_count} 条 / "
                f"总数 {latest_body.get('total')}",
            }
        )

        # ── 搜索预热（不计时，如实披露冷建）──────────────────────
        # tantivy 索引在首次搜索时于网关内冷建（500k 文档）；预热
        # 一次把冷建耗时单独记账，计时轮只测稳态。预热本身失败
        # 即真失败，不吞。
        warm_started = time.perf_counter()
        warm_status, warm_body = get(
            "/v1/sessions/search?q="
            + urllib.parse.quote("复盘") + "&limit=20&offset=0")
        report["search_warmup_ms"] = round(
            (time.perf_counter() - warm_started) * 1000, 1)
        report["search_warmup_mode"] = warm_body.get("mode")
        if warm_status != 200:
            raise RuntimeError(
                f"搜索预热失败：{warm_status} {warm_body}")

        # ── 搜索：常见 2 字 / 3 字 / 主题词 / 单字降级 ───────────
        searches = {
            "常见 2 字（复盘）": "复盘",
            "3 字短语（季度复盘）": "季度复盘",
            "主题词（供应链）": "供应链",
            "单字降级（客）": "客",
        }
        search_timing: Dict[str, Dict[str, Any]] = {}
        for label, query in searches.items():
            path = f"/v1/sessions/search?q={urllib.parse.quote(query)}&limit=20&offset=0"
            search_timing[label] = _timed(
                lambda p=path: get(p), rounds=SEARCH_ROUNDS
            )
        # Deep-offset pages (database-93dee95f89a3): scan deep
        # page near the 62.5k single-char tail and indexed page
        # past the old 1000-hit tantivy clamp. One search at
        # the exact offset, not one re-scan per 200 rows.
        # Offsets scale with the dataset; at the gated 500k
        # rows they are exactly 60000 (scan tail) / 10000.
        scan_deep_offset = max(0, seed["rows"] // 8 - 2500)
        index_deep_offset = min(10000, seed["rows"] // 2)
        deep_searches = {
            f"单字降级深分页（客 offset={scan_deep_offset}）": (
                "客", scan_deep_offset),
            f"索引深分页（复盘 offset={index_deep_offset}）": (
                "复盘", index_deep_offset),
        }
        # Deep rounds execute after the mount measurement
        # below: 40 full-hit-set scans evict the page cache
        # and would tax the mount row for search work it does
        # not do (mount p95 2063.3ms run 53286105771 vs
        # 1333.8ms before deep rows existed). Mount keeps its
        # original conditions; deep rows stay strict-gated.
        _, fts_body = search_timing["常见 2 字（复盘）"]["value"]
        _, scan_body = search_timing["单字降级（客）"]["value"]
        report["checks"].append(
            {
                "name": "搜索走全文索引（tantivy/FTS5）",
                "ok": fts_body.get("mode") in ("tantivy-bigram", "fts5-bigram")
                and not fts_body.get("degraded")
                and bool(fts_body.get("ready"))
                and int(fts_body.get("total") or 0) > 0,
                "detail": f"mode={fts_body.get('mode')} ready={fts_body.get('ready')} "
                f"total={fts_body.get('total')}",
            }
        )
        report["checks"].append(
            {
                "name": "单字查询降级并明说变慢",
                "ok": scan_body.get("mode") == "scan"
                and bool(scan_body.get("degraded"))
                and "变慢" in str(scan_body.get("notice") or ""),
                "detail": f"mode={scan_body.get('mode')} notice={scan_body.get('notice')}",
            }
        )

        # ── 挂载并发 history（现行前端 page_size=200）────────────
        # ui2 loadHistory/loadHistoryBySession 均 page_size=200，
        # 标题走会话列表 titles；旧脚本模拟的无分页全量 history
        # 挂载已不是现行契约（database-90ba6bd17436 改瞄）。
        def first_screen() -> List[Tuple[int, Any]]:
            ids = [f"session-{i:04d}" for i in range(min(20, args.sessions))]

            def one(session_id: str) -> Tuple[int, Any]:
                return get(
                    f"/v1/chat/history?session_id={session_id}"
                    "&page_size=200")

            with ThreadPoolExecutor(max_workers=8) as pool:
                return list(pool.map(one, ids))

        _warm = time.perf_counter()
        first_screen()
        report["mount_warmup_ms"] = round(
            (time.perf_counter() - _warm) * 1000, 1)
        mount = _timed(first_screen, rounds=20)
        for label, (query, deep_offset) in deep_searches.items():
            path = (
                f"/v1/sessions/search?q={urllib.parse.quote(query)}"
                f"&limit=20&offset={deep_offset}")
            search_timing[label] = _timed(
                lambda p=path: get(p), rounds=SEARCH_ROUNDS
            )
        _, deep_scan_body = search_timing[
            f"单字降级深分页（客 offset={scan_deep_offset}）"]["value"]
        _, deep_index_body = search_timing[
            f"索引深分页（复盘 offset={index_deep_offset}）"]["value"]
        report["checks"].append(
            {
                "name": "深分页真达尾部（scan+索引）",
                "ok": deep_scan_body.get("count") == 20
                and deep_scan_body.get("mode") == "scan"
                and int(deep_scan_body.get("total") or 0) > scan_deep_offset + 20
                and deep_index_body.get("count") == 20
                and deep_index_body.get("mode") in (
                    "tantivy-bigram", "fts5-bigram", "scan")
                and int(deep_index_body.get("total") or 0) > index_deep_offset + 20,
                "detail": (
                    f"scan count={deep_scan_body.get('count')} "
                    f"total={deep_scan_body.get('total')} "
                    f"index count={deep_index_body.get('count')} "
                    f"mode={deep_index_body.get('mode')} "
                    f"total={deep_index_body.get('total')}"),
            }
        )

        def row(name: str, measured: Dict[str, Any], note: str) -> None:
            report["rows"].append(
                {
                    "name": name,
                    "ms_p50": measured["ms_p50"],
                    "ms_p95": measured["ms_p95"],
                    "ms_best": measured["ms_best"],
                    "ms_worst": measured["ms_worst"],
                    "slow": measured["ms_p95"] >= SLOW_THRESHOLD_MS,
                    "note": note,
                }
            )

        row(
            "首屏 会话列表第1页（limit=50）",
            page1,
            f"返回 {page1_count}/{page1_total} 个会话，{page1_bytes} 字节",
        )
        row(
            "会话列表第2页（offset=50）",
            page2,
            "续页与第1页不重叠，滚到底继续加载",
        )
        row(
            "打开长会话 最新一页（limit=200）",
            latest,
            f"返回 {latest_count}/{(latest_body.get('total') or 0)} 条，"
            f"{_payload_bytes(latest_body)} 字节",
        )
        row(
            "加载更早的消息（offset=200）",
            older,
            f"返回 {older_count} 条，保持时间顺序",
        )
        for label, measured in search_timing.items():
            _, body = measured["value"]
            row(
                f"搜索 {label}",
                measured,
                f"mode={body.get('mode')} total={body.get('total')} "
                f"{_payload_bytes(body)} 字节"
                + (f"；{body.get('notice')}" if body.get("notice") else ""),
            )
        row(
            "挂载并发 history（20 × page_size=200）",
            mount,
            "现行前端 loadHistory 形状；标题走列表 titles 批量面",
        )

        slow = [r for r in report["rows"] if r["slow"]]
        failed = [c for c in report["checks"] if not c["ok"]]
        if failed:
            for check in failed:
                report["bottlenecks"].append(
                    f"能力校验未通过：{check['name']}（{check['detail']}）"
                )
        for item in slow:
            report["bottlenecks"].append(
                f"{item['name']} p95 {item['ms_p95']} ms 超过 {SLOW_THRESHOLD_MS:.0f} ms"
            )
        report["slow_count"] = len(slow)
        report["check_fail_count"] = len(failed)
        report["finished_at"] = _now_iso()

        fts = report["index"]
        print("\n=== 会话分页 / 搜索极限基线 ===")
        print(
            f"数据：{args.sessions} 会话 × {args.turns} 轮 = {seed['rows']} 行，"
            f"库 {seed['db_bytes'] / 1e6:.1f} MB，灌入 {seed['seed_ms'] / 1000:.1f}s"
        )
        print(
            f"索引：mode={fts.get('mode')}，建索引 {fts.get('build_ms', 0) / 1000:.1f}s，"
            f"索引体积 "
            + (
                f"{(fts.get('index_bytes') or 0) / 1e6:.1f} MB"
                if fts.get("index_bytes") is not None
                else "不可用（dbstat 未编译）"
            )
            + f"，含索引后库 {fts.get('db_bytes', seed['db_bytes']) / 1e6:.1f} MB"
        )
        print(f"门槛：p95 < {SLOW_THRESHOLD_MS:.0f} ms\n")
        print("| 操作 | p50 | p95 | 最好/最差 | 判定 | 说明 |")
        print("| ---- | --- | --- | --------- | ---- | ---- |")
        for item in report["rows"]:
            verdict = "SLOW" if item["slow"] else "OK"
            print(
                f"| {item['name']} | {item['ms_p50']} ms | {item['ms_p95']} ms | "
                f"{item['ms_best']}/{item['ms_worst']} ms | {verdict} | {item['note']} |"
            )
        print("\n能力校验：")
        for check in report["checks"]:
            print(f"- [{'PASS' if check['ok'] else 'FAIL'}] {check['name']}：{check['detail']}")
        if report["bottlenecks"]:
            print("\n瓶颈 / 判红：")
            for index, text in enumerate(report["bottlenecks"], start=1):
                print(f"{index}. {text}")
        else:
            print("\n瓶颈：无（p95 全部低于 2 秒，能力校验全绿）")

        out = args.json_report or os.path.join(
            REPO, ".acceptance", "session_scale", "report.json")
        os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
        with open(out, "w", encoding="utf-8") as handle:
            json.dump(report, handle, ensure_ascii=False, indent=2)
        print(f"\n报告：{out}")
        p95 = {r["name"]: r["ms_p95"] for r in report["rows"]}
        print(
            "SESSION_SCALE_EVIDENCE "
            f"sessions={args.sessions} turns={args.turns} "
            f"rows={seed['rows']} db_bytes={seed['db_bytes']} "
            f"index_bytes={fts.get('index_bytes')} "
            f"search_mode={fts_body.get('mode')} "
            f"search_total={fts_body.get('total')} "
            f"warmup_ms={report['search_warmup_ms']} "
            f"tantivy_build_ms={fts.get('tantivy_build_ms')} "
            f"list_warmup_ms={report['list_warmup_ms']} "
            f"bg_status={report['bg_before_list'].get('status')} "
            f"chat_step_ms={report['bg_before_list'].get('chat_step_ms')} "
            f"chat_breakdown={report['bg_before_list'].get('chat_step_detail')} "
            f"mount_warmup_ms={report['mount_warmup_ms']} "
            f"slow_count={report['slow_count']} "
            f"check_fail_count={report['check_fail_count']} "
            "p95_ms=" + ",".join(
                f"{name}:{value}" for name, value in p95.items()))
        if args.strict and (report["slow_count"] or report["check_fail_count"]):
            return 1
        return 0
    finally:
        inst.stop(cleanup=not args.keep)
        if args.keep:
            print(f"数据目录保留：{inst.root}")


def _parse_args(argv: Optional[List[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="会话分页与历史搜索极限基线")
    parser.add_argument("--sessions", type=int, default=1000)
    parser.add_argument("--turns", type=int, default=500)
    parser.add_argument("--port-base", type=int, default=25080)
    parser.add_argument("--data-root", default=None)
    parser.add_argument("--keep", action="store_true", help="保留临时数据目录")
    parser.add_argument("--json-report", default=None,
                        help="报告 JSON 路径（默认 .acceptance/session_scale/report.json）")
    parser.add_argument("--strict", action="store_true", help="超 2 秒或能力校验失败时退出码 1")
    return parser.parse_args(argv)


if __name__ == "__main__":
    raise SystemExit(run(_parse_args()))
