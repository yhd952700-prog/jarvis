"""试跑区（第三季 S3-1，规格第五节「Bot 试用期 + 试跑区」配套）。

隔离试跑环境：Bot 的例程/任务先在试跑区里跑，产出与预估花费并排成
报告，机主经既有审批流放行才转正式，驳回就留在试跑区。

隔离实现（与正式数据面零共享）
--------------------------------
- 每个 Bot 一个目录 ``<trial_root>/<bot_key>/``，每次试跑一个子目录
  ``runs/<run_id>/``；试跑的员工库是该目录里的独立
  ``jarvis_employees.json``（独立 ``EmployeeStore`` 实例），工作文件
  只许写进 ``runs/<run_id>/work/``。
- 执行器（``executor``）只拿到试跑上下文（试跑 store + 试跑工作目录），
  拿不到正式 store 的句柄；本模块自身在放行前绝不写正式面。
- ``trial_root`` 默认落在正式员工库同级目录下的 ``trial_zone/``
  （跟随 ``EmployeeStore`` 的路径重定向，隔离验证可整体搬走），
  测试/调用方可显式传 root。

花费口径
--------
预估花费与用量账本同口径：执行器回报真实 usage 快照
（``{"model", "tokens_in", "tokens_out", "calls"}`` 或带 ``by_label``），
用 ``src/ai/budget.py`` 的 ``_cost_for_usage`` 估算——它与账本共用
模型注册表定价（``estimated_cost_per_1k``）；未定价模型记
``complete=False`` + 未定价调用数，绝不记 0 元假账。

转正式（机主放行）
------------------
``request_promotion`` 向既有审批流（``ApprovalWorkflow``，经
``ProbationGate`` 的同一 workflow 单例）提交一条放行审批；
``decide_promotion(approved=True)`` 才把 Bot 写进正式员工库
（试用期状态置 ``promoted``、origin="trial_promotion"——试跑区就是
试用期的考场，放行即转正），并在试跑报告上标记 ``promoted``；
驳回则只标记 ``promotion_status="rejected"``，正式面零写入。
"""

from __future__ import annotations

import json
import logging
import os
import stat
import time
import uuid
from pathlib import Path
from typing import Any, Callable, Dict, Optional

from src.common.atomic_write import atomic_write_text, exclusive_file_lock
from src.common.trial_value import (
    approver_or_none,
    bot_key_or_none,
    clean_error,
    clean_output,
    clean_report,
    decision_or_none,
    dir_key,
    reason_or_none,
    routine_or_none,
    run_id_or_none,
    usage_judged,
)

logger = logging.getLogger("jarvis.ai.trial_zone")


def _safe_key(bot_key: str) -> str:
    """Bot key → 目录名（trial_value.dir_key 唯一权威：安全键不变，
    有损键带哈希后缀，不同 Bot 永不共用同一试跑目录）。"""
    return dir_key(bot_key)


def estimate_cost(usage: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    """按用量账本同口径估算一次试跑的花费（见模块 docstring）。

    check-b：用量先经 trial_value 判定（影子键折叠、冲突/垃圾
    已知字段读 incomplete，绝不读成 complete 零花费）；花费与
    未定价调用数只认判定数值，垃圾读 0 + incomplete。
    """
    if usage is None or usage == {}:
        return {"cost": 0.0, "complete": True, "unknown_calls": 0, "usage": {}}
    judged, shape_ok = usage_judged(usage)
    from .budget import _cost_for_usage

    cost, complete, unknown_calls = _cost_for_usage(judged)
    if type(cost) in (int, float) and cost == cost \
            and cost not in (float("inf"), float("-inf")) \
            and 0 <= cost <= 10 ** 12:
        judged_cost = float(cost)
    else:
        judged_cost, complete = 0.0, False
    if type(unknown_calls) is int and 0 <= unknown_calls <= 10 ** 12:
        judged_unknown = unknown_calls
    else:
        judged_unknown, complete = 0, False
    return {
        "cost": judged_cost,
        "complete": bool(complete) and shape_ok,
        "unknown_calls": judged_unknown,
        "usage": judged,
    }


class TrialZone:
    """试跑区：隔离运行 + 报告 + 放行转正式。"""

    def __init__(
        self,
        root: Optional[Any] = None,
        formal_store: Any = None,
        gate: Any = None,
    ) -> None:
        if root is None:
            from .employee_store import EmployeeStore

            root = Path(EmployeeStore().path).parent / "trial_zone"
        if not isinstance(root, (str, os.PathLike)) or not str(root):
            raise ValueError("invalid trial root shape")
        self.root = Path(root)
        self._formal_store = formal_store
        self._gate = gate

    # -- 路径 ------------------------------------------------------

    def bot_dir(self, bot_key: str) -> Path:
        return self.root / _safe_key(bot_key)

    def run_dir(self, bot_key: str, run_id: str) -> Path:
        return self.bot_dir(bot_key) / "runs" / _safe_key(run_id)

    def _formal(self) -> Any:
        if self._formal_store is None:
            from .employee_store import EmployeeStore

            self._formal_store = EmployeeStore()
        return self._formal_store

    def _gate_or_default(self) -> Any:
        if self._gate is None:
            from .probation import get_default_gate

            self._gate = get_default_gate()
        return self._gate

    # -- 试跑 ------------------------------------------------------

    def run_trial(
        self,
        bot_key: str,
        routine: str,
        executor: Callable[[Dict[str, Any]], Dict[str, Any]],
    ) -> Dict[str, Any]:
        """在隔离目录里跑一次例程/任务，产出报告（实际产出 + 预估花费并排）。

        ``executor(ctx)`` 只拿到试跑上下文：``ctx["store"]`` 是试跑
        目录内的独立 ``EmployeeStore``，``ctx["workdir"]`` 是试跑
        工作目录；返回 ``{"output": ..., "usage": {...}|None}``。
        执行器抛错如实记进报告（status="failed"），不伪装成功。
        """
        from .employee_store import EmployeeStore
        from .probation import new_probation_record

        bot_key = bot_key_or_none(bot_key)
        routine = routine_or_none(routine)
        if bot_key is None or routine is None:
            raise ValueError("invalid trial bot_key/routine shape")
        if not callable(executor):
            raise ValueError("trial executor must be callable")

        run_id = f"trial-{uuid.uuid4().hex[:10]}"
        run_dir = self.run_dir(bot_key, run_id)
        workdir = run_dir / "work"
        workdir.mkdir(parents=True, exist_ok=True)
        trial_store = EmployeeStore(path=str(run_dir / "jarvis_employees.json"))
        # 试跑 Bot 只存在于试跑库里，正式名册查不到它。
        trial_store.create_employee(
            name=bot_key,
            agent_count=1,
            enable_observability=False,
            probation=new_probation_record(origin="trial"),
        )
        ctx: Dict[str, Any] = {
            "bot_key": bot_key,
            "routine": routine,
            "run_id": run_id,
            "run_dir": run_dir,
            "workdir": workdir,
            "store": trial_store,
        }
        started = time.time()
        status = "completed"
        output: Any = None
        usage: Optional[Dict[str, Any]] = None
        error = ""
        try:
            result = executor(ctx) or {}
            if type(result) is not dict:
                raise TypeError("trial executor must return a dict")
            output = clean_output(result.get("output"))
            usage = result.get("usage")
        except Exception as exc:  # noqa: BLE001 - 试跑失败如实入报告
            status = "failed"
            error = clean_error(f"{type(exc).__name__}: {exc}")
            logger.warning("trial run failed bot=%s run=%s: %s",
                           bot_key, run_id, error)
        report: Dict[str, Any] = {
            "run_id": run_id,
            "bot": bot_key,
            "routine": routine,
            "status": status,
            "error": error,
            "output": output,
            "estimated_cost": estimate_cost(usage),
            "started_at": started,
            "finished_at": time.time(),
            "promotion_status": "none",
            "run_dir": str(run_dir),
        }
        stored = clean_report(report, bot_key, run_id) or report
        atomic_write_text(
            run_dir / "report.json",
            json.dumps(stored, ensure_ascii=False, indent=2))
        return report

    def get_report(self, bot_key: str, run_id: str) -> Optional[Dict[str, Any]]:
        bot_key = bot_key_or_none(bot_key)
        run_id = run_id_or_none(run_id)
        if bot_key is None or run_id is None:
            return None
        path = self.run_dir(bot_key, run_id) / "report.json"
        # check-b：只认普通文件（符号链接读缺失）、有界读、严格
        # JSON（重复键/NaN/Infinity 读缺失，不让篡改行改判状态）。
        try:
            fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK
                         | getattr(os, "O_NOFOLLOW", 0))
        except OSError:
            return None
        try:
            info = os.fstat(fd)
            if not stat.S_ISREG(info.st_mode) or info.st_size > 1_000_000:
                return None
            raw = os.read(fd, 1_000_001)
        except OSError:
            return None
        finally:
            os.close(fd)
        if len(raw) > 1_000_000:
            return None

        def _no_dupes(pairs):
            out = {}
            for key, value in pairs:
                if key in out:
                    raise ValueError("duplicate report key")
                out[key] = value
            return out

        def _no_constant(name):
            raise ValueError("non-finite report value")

        try:
            data = json.loads(raw.decode("utf-8"),
                              object_pairs_hook=_no_dupes,
                              parse_constant=_no_constant)
        except (UnicodeDecodeError, ValueError, RecursionError):
            return None
        report = clean_report(data, bot_key, run_id)
        if report is None:
            return None
        # 花费只认按判定用量重算（篡改 cost 不骑行），run_dir
        # 只认寻址路径（篡改字段不骑行）。
        report["estimated_cost"] = estimate_cost(
            report["estimated_cost"]["usage"])
        report["run_dir"] = str(path.parent)
        return report

    def _report_lock(self, bot_key: str, run_id: str):
        path = self.run_dir(bot_key, run_id) / "report.json"
        return exclusive_file_lock(f"{path}.lock", description="试跑报告")

    def _save_report(self, bot_key: str, run_id: str,
                     report: Dict[str, Any]) -> None:
        # run_id 只认调用方寻址值，绝不认报告文件里的字段（防改向写）；
        # 落盘只写白名单判定字段（check-b，未知字段不回写）。
        path = self.run_dir(bot_key, run_id) / "report.json"
        stored = clean_report(report, bot_key, run_id)
        if stored is None:
            raise ValueError("invalid trial report shape")
        atomic_write_text(
            path, json.dumps(stored, ensure_ascii=False, indent=2))

    # -- 放行转正式 --------------------------------------------------

    def request_promotion(self, bot_key: str, run_id: str) -> Dict[str, Any]:
        """为一次试跑提交放行审批（既有审批流）；返回带 approval_id 的报告视图。"""
        # 报告读→改 promotion→整份覆盖跨进程串行：无锁时与
        # decide 并发会互相覆盖 promotion_status/approval_id。
        # check-b：先判定 bot/run 再寻址/加锁，填充或影子拼写
        # 不再落到另一个目录的锁上（并发守卫不被绕、stray 目录不生）。
        bot_key = bot_key_or_none(bot_key)
        run_id = run_id_or_none(run_id)
        if bot_key is None or run_id is None \
                or self.get_report(bot_key, run_id) is None:
            return {"ok": False, "reason": "trial_run_not_found"}
        with self._report_lock(bot_key, run_id):
            return self._request_promotion_locked(bot_key, run_id)

    def _request_promotion_locked(self, bot_key, run_id):
        report = self.get_report(bot_key, run_id)
        if report is None:
            return {"ok": False, "reason": "trial_run_not_found"}
        if report.get("status") != "completed":
            return {"ok": False, "reason": "trial_run_not_completed"}
        if report.get("promotion_status") == "pending":
            return {"ok": False, "reason": "promotion_already_pending",
                    "approval_id": report.get("promotion_approval_id")}
        if report.get("promotion_status") == "promoted":
            return {"ok": False, "reason": "promotion_already_promoted"}
        if report.get("promotion_status") == "rejected":
            return {"ok": False, "reason": "promotion_rejected"}
        gate = self._gate_or_default()
        req = gate.workflow.submit(
            subject=f"试跑放行：{bot_key}",
            action=f"trial_promotion:{run_id}",
            requester=bot_key,
            risk_level="HIGH",
        )
        report["promotion_status"] = "pending"
        report["promotion_approval_id"] = req.id
        self._save_report(bot_key, run_id, report)
        return {"ok": True, "approval_id": req.id, "report": report}

    def decide_promotion(
        self,
        bot_key: str,
        run_id: str,
        approver: str,
        approved: bool,
        reason: str = "",
    ) -> Dict[str, Any]:
        """机主决策：批准 → Bot 转正式；驳回 → 留在试跑区，正式面零写入。"""
        approved = decision_or_none(approved)
        approver = approver_or_none(approver)
        reason = reason_or_none(reason)
        if approved is None or approver is None or reason is None:
            return {"ok": False, "reason": "invalid_decision_shape"}
        bot_key = bot_key_or_none(bot_key)
        run_id = run_id_or_none(run_id)
        if bot_key is None or run_id is None \
                or self.get_report(bot_key, run_id) is None:
            return {"ok": False, "reason": "trial_run_not_found"}
        with self._report_lock(bot_key, run_id):
            return self._decide_promotion_locked(
                bot_key, run_id, approver, approved, reason)

    def _decide_promotion_locked(self, bot_key, run_id, approver,
                                 approved, reason=""):
        report = self.get_report(bot_key, run_id)
        if report is None:
            return {"ok": False, "reason": "trial_run_not_found"}
        approval_id = str(report.get("promotion_approval_id") or "")
        if not approval_id or report.get("promotion_status") != "pending":
            return {"ok": False, "reason": "no_pending_promotion"}
        gate = self._gate_or_default()
        decided = (
            gate.workflow.approve(approval_id, approver, reason)
            if approved
            else gate.workflow.reject(approval_id, approver, reason)
        )
        if decided is None:
            return {"ok": False, "reason": "approval_workflow_refused"}
        if not approved:
            report["promotion_status"] = "rejected"
            report["promotion_decided_by"] = approver
            report["promotion_decided_at"] = time.time()
            self._save_report(bot_key, run_id, report)
            return {"ok": True, "promoted": False, "report": report}

        # 放行：写正式员工库。已存在的同名正式 Bot 不覆盖配置，只把
        # 试用期状态置为转正（origin 记 trial_promotion）。
        from .probation import legacy_probation_record

        formal = self._formal()
        existing = formal.load(bot_key)
        promoted_record = legacy_probation_record()
        promoted_record["origin"] = "trial_promotion"
        promoted_record["history"] = [
            {
                "event": "promoted_from_trial",
                "at": time.time(),
                "run_id": run_id,
                "approver": approver,
            }
        ]
        if existing is None:
            formal.create_employee(
                name=bot_key,
                agent_count=1,
                enable_observability=False,
                probation=promoted_record,
            )
        else:
            existing.probation = promoted_record
            formal.save(existing)
        report["promotion_status"] = "promoted"
        report["promotion_decided_by"] = approver
        report["promotion_decided_at"] = time.time()
        self._save_report(bot_key, run_id, report)
        return {"ok": True, "promoted": True, "report": report}
