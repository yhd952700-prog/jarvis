"""运行时 API 调用观察（B-19 196 候选 + B-01/13/14/17 legacy 面）。

目的：为弃用观察流程积累**零调用证据**。此前只有代码引用统计
（API196-REGISTRY-20261219），运行时调用日志为空，删除门无法推进。
Hughes 2026-12-19 改裁：观察后**分批删**，每批仍须观察证据 +
Hughes 批准；本模块只计数，不删、不改任何路由行为。

安全口径（硬约束）：
* 只记 (method, 路由模板, 状态类, 调用方类别) 四元组计数与首末次时间；
  路由模板来自 scope["route"].path（如 /v1/a2a/notifications/{notice_id}），
  绝不记原始路径（内嵌 id/token）、query、请求/响应体、请求头原文、
  凭证、principal、IP。调用方类别由 UA 粗分类得出，UA 原文不落盘。
* 只观察登记面：196 候选剩余组前缀（2026-12-25 对账 integration
  ab96c32a5 openapi.yaml：登记剩余 63 ops 中 38 在位，其中
  deprecated 36 ops 全在 CANDIDATE_PREFIXES 内、selfmod 提案
  列表/创建 2 ops 已转正式面不观察；另 selfmod 确认链 6 ops
  同为正式面。25 ops 已由后续已批准清理删除、openapi 缺席。
  非 196 的 deprecated op POST /v1/knowledge/query 2026-12-29
  纳入观察面（精确路由，正式面 /search 不计数），登记于
  docs/API196-DELETE-LIST-20261225.md）与
  legacy 面（B-01 /v1/spaces、B-17 /v1/team + /v1/employees；
  B-14 /v1/connection-center 已于 2026-12-23 删除撤登记）。
  其余请求零写入，标签空间有界（登记面路由数固定）。
* 双引擎口径（Hughes 2026-12-19「要带双引擎」）：Python 网关是
  状态单一真相，Node sidecar 只做执行、不持有业务状态、不双写；
  本计数库只由 Python 网关写，sidecar 经网关调用 legacy 面时
  同样被计数（caller_class=sidecar，须带 X-Jarvis-Client: node-sidecar）。

持久化：SQLite（connect_no_mmap，禁 WAL mmap），经
resolve_store_path 落数据根，重启不归零——零调用证据跨重启成立。
观察起点在建库时写入 meta，snapshot 如实报告观察时长；
观察时长不足时零调用只表示「观察窗内未见调用」，不构成删除授权。
写入失败 fail-open：计数绝不拖垮请求，失败计入 dropped 暴露；
但证据读数 fail-closed（B28，console 账本先例）：账本损坏/形态
不对/有 dropped/登记不全时 snapshot 的 observation_gate 无效、
零调用清单清空，不可读绝不读成零调用。

观察时钟启动（2026-12-20 分片 A 审计修复）：网关 lifespan 启动即调
``start_observation()`` 建库写起点，不再等首个登记面请求——惰性建库
下无登记面流量时 DB 永不存在、时钟永不走，而零流量恰是删除门最
关心的场景。审计实态（同日）：合并后本机无常驻网关跑新代码，
DB 不存在、起点无值、计数 0 行属「观察从未启动」，不是零调用证据。
删除退出门（Hughes 2026-12-20 加速门）：静态零引用十查 + 本计数
核对（实态如实、测试流量不冒充）+ 完整回归 + Hughes 一次批准，
不再等日历天数。
"""
from __future__ import annotations

import hashlib
import os
import queue
import sqlite3
import threading
import time
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple

#: 双引擎线协议常量单源：dual_engine_registry（治理接管 A+D 合并
#: 时改 import，本地常量已删，禁双定义）。
from ..common.api_usage_value import (  # noqa: E402
    CALLER_CLASSES as _CALLER_CLASSES_VALUE,
)
from ..common.api_usage_value import (  # noqa: E402
    STATUS_CLASSES,
    count_or_none,
    db_path_or_raise,
    finite_epoch,
    header_pairs_or_empty,
    method_or_none,
    methods_or_empty,
    ops_or_empty,
    queue_maxsize_or_default,
    routes_or_empty,
    status_class as _status_class_value,
    template_or_none,
    timeout_or_zero,
)
from ..common.dual_engine_registry import (  # noqa: E402
    GATEWAY_CLIENT_HEADER,
    SIDECAR_CLIENT_VALUE,
)

#: 196 候选剩余组前缀（2026-12-26 对账：a2b/distill/slack/a3s
#: 四组 ops 已删净、openapi 零在位，随 commerce/fleet/resident-pump
#: 一并撤前缀；余四组 32 deprecated ops 全覆盖。守卫测试
#: test_candidate_prefixes_cover_openapi_deprecated_ops 钉死
#: 「每前缀至少一 op + deprecated 候选无一漏观察」，防再漂移）。
CANDIDATE_PREFIXES: Tuple[str, ...] = (
    "/v1/a2a", "/v1/a3m", "/v1/accounts",
    "/v1/auth",
    # 非 196 deprecated 单列面（2026-12-29 线5删旧）：精确路由，
    # _under 只命中 query 本身，正式面 /v1/knowledge/search 不计数。
    # 调用方已全迁 search（界面 R17/测试 R20），本面与旧 5 面
    # 同批走加速门报 Hughes 一次批删除，批删后观察行同步撤。
    "/v1/knowledge/query",
)

#: legacy 面登记：前缀 -> (治理 ID, 唯一权威, 清除条件)。
#: 此处只管观察计数；权威登记以治理接管分片 D 的登记表为准，
#: 不另造第二份权威表。
LEGACY_SURFACES: Dict[str, Dict[str, str]] = {
    "/v1/spaces": {
        "id": "B-01",
        "authority": "company_spaces+space_memberships",
        "clear_condition": "前端已零调用（实测 0）；观察窗内运行时零调用"
                           "+legacy 空间回填对账后撤兼容面，删 spaces.db 走删除门",
    },
    "/v1/team": {
        "id": "B-17",
        "authority": "workbench bots",
        "clear_condition": "身份写已 409 只读；dispatcher 按 kind 名册"
                           "改按 bots 能力选 worker 后归档 team_members",
    },
    "/v1/employees": {
        "id": "B-17",
        "authority": "workbench bots",
        "clear_condition": "前端仍调用（实测 13 处引用）；employee_store "
                           "运行态迁 bots/advanced_config 后写面降 409 归档",
    },
}

#: 已知完整 op 清单的 legacy 面（gate 登记完整性对账用）。
#: B-14 connection-center 已删除，其登记随删（2026-12-23）。
_KNOWN_SURFACE_OPS: Dict[str, Tuple[Tuple[str, str], ...]] = {}

#: legacy 面观察 epoch（Unix 秒）：调用方迁移落地时刻。此前调用是
#: 迁移前预期流量，永久计入会使观察窗永远无法归零；gate 只计
#: epoch 后调用（last_seen >= epoch），epoch 前调用如实单列
#: pre_epoch_ops 不隐藏。epoch 后仍有调用照常使 gate 无效。
SURFACE_EPOCHS: Dict[str, float] = {}

#: candidate196 迁完面观察 epoch（2026-12-29 线5删旧第二十四批）：
#: 旧 6 面调用方已全迁正式面（界面 R17 12:54 PST + 测试 R20
#: 13:10 PST，取整 13:11 America/Tijuana = 1798578660）。
#: 迁移前预期流量永久计入会使零调用清单永远归不了零，故与
#: legacy SURFACE_EPOCHS 同口径：zero_call 只计 epoch 后调用
#: （last_seen >= epoch），epoch 前调用单列 pre_epoch 不隐藏；
#: epoch 后仍有调用照常使零调用不成立。retain 面不登记 epoch。
CANDIDATE_OP_EPOCHS: Dict[Tuple[str, str], float] = {
    ("POST", "/v1/accounts/backup/export"): 1798578660.0,
    ("POST", "/v1/accounts/backup/import"): 1798578660.0,
    ("POST", "/v1/accounts/delete-my-data"): 1798578660.0,
    ("POST", "/v1/accounts/export/all"): 1798578660.0,
    ("POST", "/v1/accounts/recovery/local"): 1798578660.0,
    ("POST", "/v1/knowledge/query"): 1798578660.0,
}

#: legacy 协作空间读面观察种类（任务统一第五期删面前证据）：
#: HTTP 计数（/v1/spaces）分不清权威视图与 legacy 视图，故在
#: ConvergedSpaces 真正吐 legacy 视图/别名/写拒绝时另计。
#: 只记种类计数与首末次时间，绝不记 space_id/principal。
LEGACY_SPACE_READ_KINDS = (
    "list_legacy", "get_legacy", "alias_resolved",
    "write_rejected_legacy",
)

_CLIENT_HEADER_VALUES = {
    SIDECAR_CLIENT_VALUE: "sidecar",
    "desktop": "desktop",
    "automation": "automation",
    "plugin": "automation",
}


def _under(template: str, prefix: str) -> bool:
    return template == prefix or template.startswith(prefix + "/")


def classify_template(template: Any) -> Optional[Dict[str, str]]:
    """路由模板 -> 观察分组；不在登记面返回 None（不计数）。

    形状判定归 api_usage_value：带 query/空白/超长的原始路径
    （内嵌 id/token）绝不进证据账本（api-check）。"""
    template = template_or_none(template)
    if template is None:
        return None
    for prefix, meta in LEGACY_SURFACES.items():
        if _under(template, prefix):
            return {"group": "legacy", "surface": prefix, "id": meta["id"]}
    for prefix in CANDIDATE_PREFIXES:
        if _under(template, prefix):
            return {"group": "candidate196", "surface": prefix, "id": "B-19"}
    return None


def caller_class(headers: Any) -> str:
    """粗分类调用方；只返回类别，请求头原文绝不落盘。

    头解析唯一权威 multidict 单出口（global25-a）：重复头冲突/
    非字符串键值 fail-closed 归 unknown，绝不后写胜出改判类别。
    """
    from ..common.http_headers import (
        HttpHeadersError,
        headers_from_mapping_or_pairs,
    )

    try:
        parsed = headers_from_mapping_or_pairs(headers)
        declared = _CLIENT_HEADER_VALUES.get(
            (parsed.get(GATEWAY_CLIENT_HEADER) or "").strip().lower())
        if declared:
            return declared
        ua = (parsed.get("user-agent") or "").lower()
    except HttpHeadersError:
        return "unknown"
    if any(t in ua for t in ("mozilla", "chrome", "safari", "firefox", "edge")):
        return "browser"
    if any(t in ua for t in ("electron", "jarvis-desktop", "tauri")):
        return "desktop"
    if any(t in ua for t in ("curl", "python", "httpx", "node", "bot", "cron")):
        return "automation"
    return "unknown"


def _status_class(status_code: Any) -> str:
    # 只有真 int 状态码分类；float/字符串/bool/inf 读 other 不崩。
    return _status_class_value(status_code)


class ApiUsageStore:
    """登记面调用计数库（单写者：Python 网关）。

    写路径两条、同一把锁串行、每条记录恰好一次 INSERT（不双写）：
    ``record`` 同步直写（直接调用方/测试语义不变）；``enqueue``
    有界队列 + 单写者线程（网关 logging 中间件用，CA③）——事件
    循环上只做路由模板分类与 put_nowait，SQLite INSERT+commit 与
    头解析全在写者线程，慢盘/锁等待不再冻结全循环。队列满或写
    失败计入 dropped 如实暴露（gate 随之无效），绝不静默丢；
    ``flush`` 供关机与 snapshot 读前排空（read-your-writes）。
    """

    def __init__(self, db_path: Optional[str] = None,
                 queue_maxsize: int = 1024) -> None:
        if db_path is None:
            from ..common.data_paths import resolve_store_path

            db_path = resolve_store_path(
                "api_usage_observation.db",
                Path(__file__).resolve().parents[2]
                / "data" / "api_usage_observation.db",
                env_var="JARVIS_API_USAGE_DB",
            )
        self.db_path = db_path_or_raise(db_path)
        self._lock = threading.Lock()
        self._conn: Optional[sqlite3.Connection] = None
        self._dropped = 0
        self._dropped_lock = threading.Lock()
        # dropped 落账本标记（第二十九批）：丢写计数此前只在内存，
        # 网关重启后归零、gate 重新有效，丢掉的调用永久消失，
        # 与「重启不归零」口径不符。首次丢写成功落 meta 后置位，
        # 后续丢写只记内存，避免队列满时在事件循环上反复 commit；
        # 重启读回 >=1 即 gate 仍无效（精确总数以本进程内存为准，
        # 跨重启读数为下限，如实不冒充精确）。
        self._dropped_persisted = False
        # 账本文件指纹（第三十一至三十三批）：连接缓存后文件被删/
        # 被换，缓存连接仍读旧 inode，gate 照样有效、零调用照列；
        # 同一 inode 原地外部改写（删计数行、回拨观察起点）同样
        # 洗白证据；同 size 同 mtime_ns 等长改写 stat 指纹全同
        # 照样漏检。建连时捕获 (st_dev, st_ino, st_size,
        # st_mtime_ns, sha256 内容哈希)，自家每次 commit 后在锁内
        # 刷新，缓存连接每次使用前核验指纹未变，缺失/被换/被改
        # fail-closed。计数行数有界（登记面固定），全文件哈希
        # 成本有界。
        self._ledger_identity: Optional[
            Tuple[int, int, int, int, str]] = None
        self._queue: "queue.Queue[Any]" = queue.Queue(
            maxsize=queue_maxsize_or_default(queue_maxsize))
        self._writer_thread: Optional[threading.Thread] = None
        self._writer_lock = threading.Lock()

    def _note_dropped(self) -> None:
        with self._dropped_lock:
            self._dropped += 1
            need_persist = not self._dropped_persisted
            value = self._dropped
        if not need_persist:
            return
        # 首次丢写落账本 meta（第二十九批）：账本本身坏掉时落盘
        # 失败如实保留内存计数，snapshot 仍以账本不可读 fail-closed；
        # 下一次丢写再重试落盘，不静默放弃跨重启证据。
        try:
            with self._lock:
                conn = self._connect()
                conn.execute(
                    "INSERT OR REPLACE INTO api_usage_meta(key, value)"
                    " VALUES ('dropped_writes', ?)",
                    (str(max(value, self._dropped)),),
                )
                conn.commit()
                self._capture_ledger_identity()
            with self._dropped_lock:
                self._dropped_persisted = True
        except Exception:  # noqa: BLE001 - 落盘失败不拖垮调用方
            pass

    def _ledger_content_hash(self) -> str:
        digest = hashlib.sha256()
        try:
            with open(self.db_path, "rb") as handle:
                for chunk in iter(lambda: handle.read(65536), b""):
                    digest.update(chunk)
        except OSError as exc:
            raise ValueError("api_usage ledger file missing") from exc
        return digest.hexdigest()

    def _reject_ledger_sidecars(self) -> None:
        # WAL 侧车覆盖层（第三十四批）：本店 DELETE journal 模式
        # 永不合法产生 -wal/-shm；外部切 WAL 在覆盖层改写、再恢复
        # 主文件字节与 mtime，主文件指纹全同而 snapshot 读到覆盖
        # 层洗白证据。捕获/核验见侧车即 fail-closed。重启首连的
        # WAL 迁移 checkpoint 在捕获前已由 connect_no_mmap 完成，
        # 不在此误杀；-journal 为自家崩溃恢复面不在本批。
        for suffix in ("-wal", "-shm"):
            if os.path.lexists(self.db_path + suffix):
                raise ValueError("api_usage ledger sidecar present")

    def _capture_ledger_identity(self) -> None:
        self._reject_ledger_sidecars()
        try:
            stat = Path(self.db_path).stat()
        except OSError as exc:
            raise ValueError("api_usage ledger file missing") from exc
        self._ledger_identity = (
            stat.st_dev, stat.st_ino, stat.st_size, stat.st_mtime_ns,
            self._ledger_content_hash())

    def _verify_ledger_identity(self) -> None:
        if self._ledger_identity is None:
            return
        self._reject_ledger_sidecars()
        try:
            stat = Path(self.db_path).stat()
        except OSError as exc:
            raise ValueError("api_usage ledger file missing") from exc
        if (stat.st_dev, stat.st_ino) != self._ledger_identity[:2]:
            raise ValueError("api_usage ledger file replaced")
        if (stat.st_size, stat.st_mtime_ns) != self._ledger_identity[2:4]:
            raise ValueError("api_usage ledger file modified externally")
        # 同 size 同 mtime_ns 等长改写（第三十三批）：stat 全同
        # 仍须核内容哈希，外部回拨起点/删行/改计数不得洗白。
        if self._ledger_content_hash() != self._ledger_identity[4]:
            raise ValueError("api_usage ledger file modified externally")

    def _connect(self) -> sqlite3.Connection:
        if self._conn is not None:
            self._verify_ledger_identity()
            return self._conn
        if self._conn is None:
            from ..common.sqlite_no_mmap import connect_no_mmap

            Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
            conn = connect_no_mmap(self.db_path, check_same_thread=False)
            # 损坏 fail-closed（B28，console 账本先例）：完整性不过或
            # 表形态不对绝不缓存连接、绝不把不可读当零调用；调用方
            # record/start fail-open 不拖垮请求，snapshot 如实报错。
            check = conn.execute("PRAGMA quick_check").fetchone()
            if not check or check[0] != "ok":
                conn.close()
                raise ValueError("api_usage ledger integrity check failed")
            conn.execute(
                "CREATE TABLE IF NOT EXISTS api_usage_counts ("
                " method TEXT NOT NULL, template TEXT NOT NULL,"
                " status_class TEXT NOT NULL, caller_class TEXT NOT NULL,"
                " group_name TEXT NOT NULL, surface TEXT NOT NULL,"
                " count INTEGER NOT NULL, first_seen REAL NOT NULL,"
                " last_seen REAL NOT NULL,"
                " PRIMARY KEY (method, template, status_class, caller_class))"
            )
            conn.execute(
                "CREATE TABLE IF NOT EXISTS api_usage_meta ("
                " key TEXT PRIMARY KEY, value TEXT NOT NULL)"
            )
            conn.execute(
                "CREATE TABLE IF NOT EXISTS legacy_space_read_counts ("
                " kind TEXT PRIMARY KEY, count INTEGER NOT NULL,"
                " first_seen REAL NOT NULL, last_seen REAL NOT NULL)"
            )
            conn.execute(
                "INSERT OR IGNORE INTO api_usage_meta(key, value)"
                " VALUES ('observation_started_at', ?)",
                (repr(time.time()),),
            )
            # legacy 读观察起点：本计数上线后首次建表/连接时刻，
            # 此前零读数不构成证据（与 observation_started_at 分开）。
            conn.execute(
                "INSERT OR IGNORE INTO api_usage_meta(key, value)"
                " VALUES ('legacy_space_read_observation_started_at', ?)",
                (repr(time.time()),),
            )
            conn.commit()
            cols = [r[1] for r in conn.execute(
                "PRAGMA table_info(api_usage_counts)")]
            if cols != ["method", "template", "status_class",
                        "caller_class", "group_name", "surface", "count",
                        "first_seen", "last_seen"]:
                conn.close()
                raise ValueError("api_usage ledger schema mismatch")
            # dropped 跨重启读回（第二十九批）：持久值形态坏掉
            # fail-closed 账本不可读，绝不读成零丢写、零调用。
            dropped_row = conn.execute(
                "SELECT value FROM api_usage_meta"
                " WHERE key = 'dropped_writes'").fetchone()
            persisted_dropped = 0
            if dropped_row is not None:
                text = dropped_row[0]
                if type(text) is not str or not text.isascii() \
                        or not text.isdigit() \
                        or (len(text) > 1 and text[0] == "0") \
                        or len(text) > 13 or int(text) > 10 ** 12:
                    conn.close()
                    raise ValueError("api_usage dropped_writes invalid")
                persisted_dropped = int(text)
                self._dropped = max(self._dropped, persisted_dropped)
                if persisted_dropped >= 1:
                    self._dropped_persisted = True
            if self._dropped > persisted_dropped:
                # 丢写补落（第三十批）：丢写发生在账本不可建时，
                # _note_dropped 当下落盘失败；账本恢复后首次成功
                # 连接若不补落，重启 dropped 归零、gate 重新有效，
                # 丢写证据被洗白。补落失败 fail-closed 不缓存连接，
                # 绝不把未落盘的丢写读成零调用。
                try:
                    conn.execute(
                        "INSERT OR REPLACE INTO api_usage_meta(key, value)"
                        " VALUES ('dropped_writes', ?)",
                        (str(self._dropped),),
                    )
                    conn.commit()
                except Exception:
                    conn.close()
                    raise
                self._dropped_persisted = True
            try:
                self._capture_ledger_identity()
            except ValueError:
                conn.close()
                raise
            self._conn = conn
        return self._conn

    def start(self) -> bool:
        """启动观察时钟：建库并写 observation_started_at（已有不重置）。

        网关 lifespan 启动时调用，使零登记面流量时观察窗也如实走动；
        此前惰性建库（首个登记面请求/管理员读才建）致时钟永不启动。
        同时预起单写者线程：首个登记面请求不在事件循环上现场建线程。
        fail-open：建库失败返回 False 并计 dropped，绝不阻断启动。
        """
        try:
            with self._lock:
                self._connect()
            ok = True
        except Exception:
            self._note_dropped()
            ok = False
        try:
            self._ensure_writer()
        except Exception:
            self._note_dropped()
            ok = False
        return ok

    def _write_one(self, item: Any) -> bool:
        """单条落盘（写者线程与同步 record 共用，同一把锁恰好一次）。"""
        method, template, status_code, headers, info = item
        try:
            now = time.time()
            with self._lock:
                conn = self._connect()
                conn.execute(
                    "INSERT INTO api_usage_counts VALUES (?,?,?,?,?,?,1,?,?)"
                    " ON CONFLICT(method, template, status_class, caller_class)"
                    " DO UPDATE SET count = count + 1, last_seen = excluded.last_seen",
                    (method, template,
                     _status_class(status_code), caller_class(headers),
                     info["group"], info["surface"], now, now),
                )
                conn.commit()
                self._capture_ledger_identity()
            return True
        except Exception:
            self._note_dropped()
            return False

    @staticmethod
    def _classify(method: Any, scope: Any, status_code: Any,
                  headers: Any) -> Optional[tuple]:
        if not isinstance(scope, dict):
            return None
        try:
            route = scope.get("route")
            template = getattr(route, "path", None)
        except Exception:  # noqa: BLE001 - 垃圾 scope 读非登记面
            return None
        info = classify_template(template)
        clean_method = method_or_none(method)
        if info is None or clean_method is None:
            return None
        template = template_or_none(template)
        method = clean_method
        # 头快照成对列表：写者线程晚些解析时不依赖请求对象存活，
        # 原文仍只进 caller_class 粗分类、绝不落盘。
        snapshot_headers = header_pairs_or_empty(headers)
        return (method, template, status_code, snapshot_headers, info)

    def record(self, method: Any, scope: Any, status_code: Any,
               headers: Any = None) -> bool:
        """同步记一次登记面调用；非登记面返回 False 且零写入。永不抛错。"""
        try:
            item = self._classify(method, scope, status_code, headers)
        except Exception:
            self._note_dropped()
            return False
        if item is None:
            return False
        return self._write_one(item)

    def enqueue(self, method: Any, scope: Any, status_code: Any,
                headers: Any = None) -> bool:
        """异步记一次：只分类 + put_nowait，永不阻塞调用方（事件循环）。

        非登记面返回 False 零入队；队列满返回 False 并计 dropped
        （如实暴露、gate 随之无效），绝不静默丢、绝不等队列腾空。
        """
        try:
            item = self._classify(method, scope, status_code, headers)
            if item is None:
                return False
            self._ensure_writer()
            self._queue.put_nowait(item)
            return True
        except queue.Full:
            self._note_dropped()
            return False
        except Exception:
            self._note_dropped()
            return False

    def _ensure_writer(self) -> None:
        thread = self._writer_thread
        if thread is not None and thread.is_alive():
            return
        with self._writer_lock:
            thread = self._writer_thread
            if thread is not None and thread.is_alive():
                return
            thread = threading.Thread(
                target=self._writer_loop, name="api-usage-writer",
                daemon=True)
            thread.start()
            self._writer_thread = thread

    def _writer_loop(self) -> None:
        while True:
            item = self._queue.get()
            try:
                self._write_one(item)
            except Exception:  # noqa: BLE001 - 写者绝不能死
                self._note_dropped()
            finally:
                self._queue.task_done()

    def record_legacy_space_read(self, kind: Any) -> bool:
        """记一次 legacy 协作空间读面服务（只计数、不改行为）。

        kind 只认登记四类，未知种类拒绝计数（标签空间有界）；
        写失败 fail-open 计入 dropped，绝不拖垮读路径。同步直写：
        legacy 服务本身已是稀有路径，不进 HTTP 异步队列以免与
        /v1/spaces 计数双记同一事件的两个面。"""
        if type(kind) is not str or kind not in LEGACY_SPACE_READ_KINDS:
            return False
        try:
            now = time.time()
            with self._lock:
                conn = self._connect()
                conn.execute(
                    "INSERT INTO legacy_space_read_counts"
                    " VALUES (?,?,?,?)"
                    " ON CONFLICT(kind) DO UPDATE SET"
                    " count = count + 1, last_seen = excluded.last_seen",
                    (kind, 1, now, now),
                )
                conn.commit()
                self._capture_ledger_identity()
            return True
        except Exception:
            self._note_dropped()
            return False

    def flush(self, timeout: Optional[float] = None) -> bool:
        """等队列排空（关机/snapshot 读前）；超时返回 False 如实。"""
        wait = timeout_or_zero(timeout)
        deadline = None if wait < 0 else time.monotonic() + wait
        while self._queue.unfinished_tasks:
            if deadline is not None and time.monotonic() >= deadline:
                return False
            time.sleep(0.005)
        return True

    def snapshot(
        self,
        candidate_ops: Iterable[Tuple[str, str]] = (),
        legacy_ops: Iterable[Tuple[str, str]] = (),
    ) -> Dict[str, Any]:
        """可查询统计面：计数、零调用清单、观察窗。只读，不改计数。

        账本损坏 fail-closed（B28）：不抛错给管理员面、不把不可读
        读成零——observation_ledger_error 在位、零调用清单清空、
        每面 observation_gate 无效，删除门不得据此推进。
        读前有界排空异步队列（read-your-writes）；排不空时
        pending_writes 如实暴露未落盘条数，不把滞后读成零调用。
        """
        self.flush(timeout=2.0)
        ledger_error: Optional[str] = None
        rows: List[Any] = []
        legacy_rows: List[Any] = []
        legacy_started: Optional[float] = None
        started: Optional[float] = None
        try:
            with self._lock:
                conn = self._connect()
                rows = conn.execute(
                    "SELECT method, template, status_class, caller_class,"
                    " group_name, surface, count, first_seen, last_seen"
                    " FROM api_usage_counts"
                    " ORDER BY count DESC, template, method LIMIT 100001"
                ).fetchall()
                if len(rows) > 100000:
                    raise ValueError("api_usage ledger too large")
                started_row = conn.execute(
                    "SELECT value FROM api_usage_meta"
                    " WHERE key = 'observation_started_at'"
                ).fetchone()
                legacy_rows = conn.execute(
                    "SELECT kind, count, first_seen, last_seen"
                    " FROM legacy_space_read_counts ORDER BY kind"
                    " LIMIT 1001"
                ).fetchall()
                if len(legacy_rows) > 1000:
                    raise ValueError("legacy_space_read ledger too large")
                legacy_started_row = conn.execute(
                    "SELECT value FROM api_usage_meta"
                    " WHERE key ="
                    " 'legacy_space_read_observation_started_at'"
                ).fetchone()
                # 读后复核（第三十一批）：读中途文件被换，读到的
                # 是旧 inode 快照，磁盘证据已不是同一份，不得
                # 据此报 gate 有效。
                self._verify_ledger_identity()
            started = finite_epoch(started_row[0]) if started_row else None
            if started_row and started is None:
                raise ValueError("observation_started_at invalid")
            legacy_started = (finite_epoch(legacy_started_row[0])
                              if legacy_started_row else None)
            if legacy_started_row and legacy_started is None:
                raise ValueError(
                    "legacy_space_read_observation_started_at invalid")
            for row in rows:
                info = classify_template(row[1])
                first, last = finite_epoch(row[7]), finite_epoch(row[8])
                if method_or_none(row[0]) != row[0] or info is None \
                        or row[2] not in STATUS_CLASSES \
                        or row[3] not in _CALLER_CLASSES_VALUE \
                        or info["group"] != row[4] \
                        or info["surface"] != row[5] \
                        or count_or_none(row[6]) is None \
                        or first is None or last is None or first > last:
                    raise ValueError("api_usage count row invalid")
            for kind, count, first, last in legacy_rows:
                first_e, last_e = finite_epoch(first), finite_epoch(last)
                if kind not in LEGACY_SPACE_READ_KINDS \
                        or count_or_none(count) is None \
                        or first_e is None or last_e is None \
                        or first_e > last_e:
                    raise ValueError("legacy_space_read count row invalid")
        except Exception as exc:  # noqa: BLE001 - fail-closed 读数
            ledger_error = f"{type(exc).__name__}: {exc}"
            rows = []
            legacy_rows = []
            started = None
            legacy_started = None
        now = time.time()
        ops: Dict[Tuple[str, str], Dict[str, Any]] = {}
        for method, template, scls, ccls, group, surface, count, first, last in rows:
            entry = ops.setdefault((method, template), {
                "method": method, "template": template, "group": group,
                "surface": surface, "count": 0, "by_status": {},
                "by_caller": {}, "first_seen": first, "last_seen": last,
            })
            entry["count"] += int(count)
            entry["by_status"][scls] = entry["by_status"].get(scls, 0) + int(count)
            entry["by_caller"][ccls] = entry["by_caller"].get(ccls, 0) + int(count)
            entry["first_seen"] = min(entry["first_seen"], first)
            entry["last_seen"] = max(entry["last_seen"], last)
        called = set(ops)
        # 观察窗内调用：有 epoch 的面只计 epoch 后（last_seen>=epoch），
        # epoch 前调用不污染归零证据但在 surface 明细单列。
        called_in_window = {
            key for key, e in ops.items()
            if e["last_seen"] >= SURFACE_EPOCHS.get(e["surface"], 0.0)
        }

        def _zero(registered: Iterable[Tuple[str, str]],
                  window: bool = False,
                  extraneous: bool = False) -> List[Dict[str, str]]:
            # 全局证据无效（不可读/未启动/丢写/待写/登记混入异组面）
            # 零调用清单清空，与 candidate gate 同口径 fail-closed
            # （第二十六/二十七批）；calls_observed 不在此列，
            # 调用面本身已从清单排除。
            if (ledger_error is not None or not started or self._dropped
                    or self._queue.unfinished_tasks or extraneous):
                return []  # 不可读/丢写不读成零调用
            seen = called_in_window if window else called
            return [
                {"method": m, "template": t}
                for m, t in sorted(set(registered)) if (m, t) not in seen
            ]

        # 登记表分组核验（第二十七批）：gate 是删除证据权威，
        # 不信任调用方分组。正式面/异组面混入登记表即证据污染
        # （此前 gate 照样有效、零调用清单照列正式面），过滤后
        # 只计本组真登记面，混入使 gate 无效、清单清空。
        # 登记条目验形（第二十八批）：垃圾条目此前被 ops_or_empty
        # 静默吞掉，枚举坏掉的登记表 gate 照样有效、零调用照列，
        # 与异组混入同为证据污染。逐条按 api_usage_value 唯一
        # 形状口径验形，任一垃圾条目即 malformed 使 gate 无效、
        # 清单清空；重复/影子拼写仍去重不误杀（ops_or_empty 口径）。
        def _grouped(raw: Iterable[Tuple[str, str]],
                     group: str) -> Tuple[List[Tuple[str, str]], bool, bool]:
            malformed = False
            if raw is None or type(raw) in (str, bytes, dict):
                malformed = raw is not None and len(raw) > 0  # type: ignore[arg-type]
                entries: List[Any] = []
            else:
                try:
                    entries = []
                    for entry in raw:
                        entries.append(entry)
                        if len(entries) > 100000:
                            malformed = True
                            break
                except Exception:  # noqa: BLE001 - 枚举中途坏掉即污染
                    malformed = True
                    entries = []
            for entry in entries:
                if type(entry) not in (tuple, list) or len(entry) != 2 \
                        or method_or_none(entry[0]) is None \
                        or template_or_none(entry[1]) is None:
                    malformed = True
                    break
            ops = ops_or_empty(entries)
            mine = [
                op for op in ops
                if (classify_template(op[1]) or {}).get("group") == group]
            return mine, len(mine) != len(ops), malformed

        (candidate_registered, candidate_extraneous,
         candidate_malformed) = _grouped(candidate_ops, "candidate196")
        (legacy_registered, legacy_extraneous,
         legacy_malformed) = _grouped(legacy_ops, "legacy")
        surfaces: Dict[str, Dict[str, Any]] = {}
        for prefix, meta in LEGACY_SURFACES.items():
            mine = [e for e in ops.values() if e["surface"] == prefix]
            total = sum(e["count"] for e in mine)
            epoch = SURFACE_EPOCHS.get(prefix)
            window_mine = [
                e for e in mine
                if epoch is None or e["last_seen"] >= epoch]
            pre_epoch_ops = len(mine) - len(window_mine)
            registered_here = {
                op for op in legacy_registered if _under(op[1], prefix)}
            reasons: List[str] = []
            if ledger_error is not None:
                reasons.append("observation_ledger_unreadable")
            if not started:
                reasons.append("observation_not_started")
            if self._dropped:
                reasons.append("dropped_writes")
            if self._queue.unfinished_tasks:
                reasons.append("pending_writes")
            if legacy_extraneous:
                reasons.append("registered_ops_extraneous")
            if legacy_malformed:
                reasons.append("registered_ops_malformed")
            if window_mine:
                reasons.append("calls_observed")
            known = _KNOWN_SURFACE_OPS.get(prefix)
            if known is not None:
                if not set(known) <= registered_here:
                    reasons.append("registered_ops_incomplete")
            elif not registered_here:
                reasons.append("no_registered_ops")
            surfaces[prefix] = {
                **meta,
                "total_calls": total,
                "called_ops": len(mine),
                "observation_epoch": epoch,
                "window_started_at": (
                    max(epoch, started) if epoch and started
                    else epoch or started),
                "window_called_ops": len(window_mine),
                "pre_epoch_ops": pre_epoch_ops,
                "registered_ops": len(registered_here),
                "observation_gate": {
                    "zero_call_evidence_valid": not reasons,
                    "reasons": reasons,
                },
            }
        # candidate196 观察门（2026-12-29 线5删旧第二十五批）：与
        # legacy 面同口径 fail-closed。此前候选面无 gate，dropped>0
        # 时 zero_call_ops 照样列旧面，与模块 docstring「有 dropped
        # 零调用清单清空」不符，批删证据可被误读为零调用成立。
        candidate_reasons: List[str] = []
        if ledger_error is not None:
            candidate_reasons.append("observation_ledger_unreadable")
        if not started:
            candidate_reasons.append("observation_not_started")
        if self._dropped:
            candidate_reasons.append("dropped_writes")
        if self._queue.unfinished_tasks:
            candidate_reasons.append("pending_writes")
        if candidate_extraneous:
            candidate_reasons.append("registered_ops_extraneous")
        if candidate_malformed:
            candidate_reasons.append("registered_ops_malformed")
        if not candidate_registered:
            candidate_reasons.append("no_registered_ops")
        elif not set(CANDIDATE_OP_EPOCHS) <= set(candidate_registered):
            # 登记不全（第二十六批）：迁完 epoch 6 面缺席（如 lazy
            # 路由未补齐只枚举到子集）gate 不得有效，零调用清单
            # 同清空，防子集证据被误读为 6 面零调用成立。
            candidate_reasons.append("registered_ops_incomplete")
        candidate_gate_valid = not candidate_reasons
        return {
            "observation_started_at": started,
            "observation_days": (
                max(0.0, round((now - started) / 86400.0, 3)) if started else 0.0),
            "dropped_writes": self._dropped,
            "pending_writes": self._queue.unfinished_tasks,
            "observation_ledger_error": ledger_error,
            "observation_persisted": (
                ledger_error is None and Path(self.db_path).is_file()),
            "total_calls": sum(e["count"] for e in ops.values()),
            "candidate196": {
                "registered_ops": len(candidate_registered),
                "called_ops": sum(
                    1 for e in ops.values() if e["group"] == "candidate196"),
                "total_calls": sum(
                    e["count"] for e in ops.values()
                    if e["group"] == "candidate196"),
                "observation_gate": {
                    "zero_call_evidence_valid": candidate_gate_valid,
                    "reasons": candidate_reasons,
                },
                "zero_call_ops": (
                    [] if not candidate_gate_valid else [
                        {"method": m, "template": t}
                        for m, t in sorted(set(candidate_registered))
                        if (m, t) not in ops
                        or ops[(m, t)]["last_seen"]
                        < CANDIDATE_OP_EPOCHS.get((m, t), 0.0)
                    ]),
                # epoch 前被调过的迁完面如实单列，不隐藏不污染归零；
                # gate 无效时与零调用清单同清空，不冒充证据。
                "pre_epoch_called_ops": (
                    [] if not candidate_gate_valid else [
                        {"method": m, "template": t}
                        for m, t in sorted(CANDIDATE_OP_EPOCHS)
                        if (m, t) in ops
                        and ops[(m, t)]["last_seen"]
                        < CANDIDATE_OP_EPOCHS[(m, t)]
                    ]),
            },
            "legacy_surfaces": surfaces,
            # legacy 读面专属计数：与 /v1/spaces HTTP 计数分开，
            # 权威视图流量不污染；账本不可读时 total=None 不读成零。
            "legacy_space_reads": {
                "started_at": legacy_started,
                "total": (None if ledger_error is not None else
                          sum(int(r[1]) for r in legacy_rows)),
                "by_kind": {r[0]: int(r[1]) for r in legacy_rows},
                "last_seen": (max((float(r[3]) for r in legacy_rows),
                                  default=None)),
                "dropped_writes": self._dropped,
            },
            "legacy_zero_call_ops": _zero(
                legacy_registered, window=True,
                extraneous=legacy_extraneous or legacy_malformed),
            "ops": sorted(ops.values(), key=lambda e: (-e["count"], e["template"])),
            "deletion_gate": "加速门（Hughes 2026-12-20）：静态零引用十查 + "
                             "运行时计数核对（实态如实、测试流量不冒充）+ "
                             "完整回归 + Hughes 一次批准；不再等日历天数，"
                             "本统计不构成删除授权",
        }


_STORE: Optional[ApiUsageStore] = None
_STORE_LOCK = threading.Lock()


def get_store() -> ApiUsageStore:
    global _STORE
    with _STORE_LOCK:
        if _STORE is None:
            _STORE = ApiUsageStore()
        return _STORE


def record_api_usage(method: Any, scope: Any, status_code: Any,
                     headers: Any = None) -> bool:
    """同步喂入口（直接调用方/测试）；中间件改走 enqueue_api_usage。"""
    return get_store().record(method, scope, status_code, headers)


def enqueue_api_usage(method: Any, scope: Any, status_code: Any,
                      headers: Any = None) -> bool:
    """网关 logging_middleware 唯一喂入口（CA③）：有界队列单写者，
    事件循环上零 SQLite、零内联 import（holder 预载本函数）。"""
    return get_store().enqueue(method, scope, status_code, headers)


def record_legacy_space_read(kind: Any) -> bool:
    """legacy 读面计数喂入口（ConvergedSpaces 经网关组合根注入）。"""
    return get_store().record_legacy_space_read(kind)


def flush_api_usage(timeout: Optional[float] = 5.0) -> bool:
    """关机排空：等已入队记录全部落盘，超时如实返回 False。"""
    return get_store().flush(timeout=timeout)


def start_observation() -> bool:
    """网关 lifespan 唯一时钟启动口：建库写起点，零流量也走窗。"""
    return get_store().start()


def registered_ops(routes: Iterable[Any]) -> Tuple[List[Tuple[str, str]],
                                                   List[Tuple[str, str]]]:
    """从 app 路由表枚举登记面 ops（candidate, legacy），供零调用对账。"""
    candidate: List[Tuple[str, str]] = []
    legacy: List[Tuple[str, str]] = []
    seen = set()
    for route in _walk_routes(routes):
        try:
            template = template_or_none(getattr(route, "path", None))
            raw_methods = getattr(route, "methods", None)
        except Exception:  # noqa: BLE001 - 垃圾路由跳过
            continue
        info = classify_template(template)
        if info is None or template is None:
            continue
        for method in methods_or_empty(raw_methods):
            if method in ("HEAD", "OPTIONS"):
                continue
            key = (info["group"], method, template)
            if key in seen:
                continue
            seen.add(key)
            (legacy if info["group"] == "legacy" else candidate).append(
                (method, template))
    return candidate, legacy


def _walk_routes(routes: Iterable[Any]) -> Iterable[Any]:
    """展开 FastAPI 惰性 _IncludedRouter 包装（wrapper 无 path，
    original_router.routes 已带完整前缀）；Mount 子路由相对路径不计
    （登记面全在 include_router 挂载下）。"""
    yield from _walk_routes_seen(routes, set(), 0)


def _walk_routes_seen(routes: Any, seen: set, depth: int) -> Iterable[Any]:
    if depth > 16:
        return
    for route in routes_or_empty(routes):
        if id(route) in seen:
            continue
        seen.add(id(route))
        yield route
        try:
            included = getattr(route, "original_router", None)
            child_routes = getattr(included, "routes", None)
        except Exception:  # noqa: BLE001
            continue
        if child_routes:
            yield from _walk_routes_seen(child_routes, seen, depth + 1)
