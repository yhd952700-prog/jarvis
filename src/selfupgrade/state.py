"""状态机适配、连续失败计数、锁死与 known-good 记录。

状态机判定唯一权威在 TS 核心（双引擎第八十六批 A）：合法/瞬态
状态集、崩溃恢复计失败、失败达上限锁死、成功/解锁清零、enter
未知状态拒绝真移植 ``sidecar/src/selfupgrade-state.ts``（IPC
``selfupgrade.state``，validator 判定形 after Paperclip MIT
@76e93e69 packages/shared/src/validators/*，上游未检出未复制，
enterprise/ee 未碰），Python 旧判定全删，本模块只做适配：
快照落盘、历史、journal、known-good 留 Python 单真相，只传
typed facts——状态枚举串、失败计数与上限数值事实、detail/
reason 在位布尔，attempt_id/last_error/detail/reason 文本/
历史/路径不进 IPC。核心不可用抛错 fail-closed：不编造状态。
global_legacy 信封（进程全局判定）。

所有写操作都落到 ``D:\\JarvisSelfUpgrade\\broker\\``（测试/开发环境可覆盖）。
同一账号下这些文件挡不住恶意篡改，只防误操作和并发——与文档口径一致。
"""

from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from src.common.atomic_write import (
    atomic_write_json,
    exclusive_file_lock,
)

from src.common.state_value import (
    clean_journal_record,
    clean_known_good,
    clean_state_snapshot,
    state_detail_clean,
    state_token_or_none,
    verdict_counter_or_none,
    verdict_token_or_none,
)

from .manifest import canonical_json, sha256_bytes
from src._time import utc_now_iso_aware_seconds as _now


def _judge(method: str, params: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine import selfupgrade_state as contract

    return contract.default_client().call(
        method, contract.GLOBAL_SPACE, params)


def _counter(value: Any) -> int:
    # Verdict counter backfill is judged exact int (state-check):
    # garbage/bool/negative/huge verdicts fail closed, never echo.
    counter = verdict_counter_or_none(value)
    if counter is None:
        raise ValueError("自升级状态判定形状不对")
    return counter


def _verdict(verdict: Any) -> dict[str, Any]:
    if type(verdict) is not dict:
        raise ValueError("自升级状态判定形状不对")
    return verdict


def _verdict_state(verdict: dict[str, Any]) -> str:
    state = state_token_or_none(verdict.get("state"))
    if state is None:
        raise ValueError("自升级状态判定形状不对")
    return state


def _verdict_event(verdict: dict[str, Any]) -> str:
    event = verdict_token_or_none(verdict.get("event"))
    if event is None:
        raise ValueError("自升级状态判定形状不对")
    return event


def _read_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        raise ValueError("自升级状态文件形状不对") from None


def _clean_snap(snap: "StateSnapshot") -> "StateSnapshot":
    clean = clean_state_snapshot({
        "state": snap.state,
        "consecutive_failures": snap.consecutive_failures,
        "max_consecutive_failures": snap.max_consecutive_failures,
        "attempt_id": snap.attempt_id,
        "last_error": snap.last_error,
        "updated_at": snap.updated_at,
        "history": snap.history,
    })
    if clean is None:
        raise ValueError("自升级状态文件形状不对")
    snap.state = clean["state"]
    snap.consecutive_failures = clean["consecutive_failures"]
    snap.max_consecutive_failures = clean["max_consecutive_failures"]
    snap.attempt_id = clean["attempt_id"]
    snap.last_error = clean["last_error"]
    snap.updated_at = clean["updated_at"]
    snap.history = clean["history"]
    return snap


@dataclass
class StateSnapshot:
    state: str = "IDLE"
    consecutive_failures: int = 0
    max_consecutive_failures: int = 3
    attempt_id: str = ""
    last_error: str = ""
    updated_at: str = field(default_factory=_now)
    history: list[dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return dict(_clean_snap(self).__dict__)


class StateStore:
    def __init__(self, root: Path):
        if type(root) is not str and not isinstance(root, Path):
            raise ValueError("自升级状态目录形状不对")
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)
        self.state_path = self.root / "state.json"
        self.journal_path = self.root / "journal.jsonl"
        self.known_good_path = self.root / "known-good.json"

    # ---------------------------------------------------------------- 状态
    def load(self) -> StateSnapshot:
        # 崩溃恢复是读→计失败→落盘的 RMW：整段持转移锁，
        # 否则两个进程同时 load 同一瞬态会各计一次失败。
        with self._transition_lock():
            return self._load_locked()

    def _load_locked(self) -> StateSnapshot:
        if not self.state_path.is_file():
            return StateSnapshot()
        # Garbage snapshot fails closed readably (state-check):
        # never AttributeError/int() crash, never silently reset
        # the failure counter past the lock threshold.
        clean = clean_state_snapshot(_read_json(self.state_path))
        if clean is None:
            raise ValueError("自升级状态文件形状不对")
        snap = StateSnapshot(**clean)
        # 崩溃恢复判定在 TS 核心：上次停在瞬态按一次失败处理。
        from src.dual_engine.selfupgrade_state import numeric_fact, state_fact

        verdict = _verdict(_judge("recover", {
            "state": state_fact(snap.state),
            "consecutive_failures": numeric_fact(snap.consecutive_failures),
            "max_consecutive_failures": numeric_fact(
                snap.max_consecutive_failures),
        }))
        if verdict.get("recovered") is True:
            snap.consecutive_failures = _counter(
                verdict.get("consecutive_failures"))
            snap.last_error = f"检测到上次未完成的 {snap.state}，按失败计"
            snap.state = _verdict_state(verdict)
            snap.history.append({"at": _now(), "event": "crash_recovery", "detail": snap.last_error})
            self.save(snap)
        return snap

    def _transition_lock(self):
        return exclusive_file_lock(
            f"{self.state_path}.lock", description="自升级状态")

    def _refresh(self, snap: StateSnapshot) -> None:
        """锁内把磁盘上更新的计数/历史并入 snap（防陈旧快照覆盖）。

        两个进程各 load 一份后先后 failure：后者若按自己那份
        failures=0 判定落盘，计数只到 1，锁死门槛被绕过。磁盘
        计数/历史与 snap 不同即有人先写过：计数、历史、上限以
        磁盘为准（attempt_id 是本进程当前尝试，保留本地值）。
        磁盘垃圾 fail-closed 拒绝（state-check），不按陈旧快照
        继续判定绕锁。
        """
        _clean_snap(snap)
        if not self.state_path.is_file():
            return
        clean = clean_state_snapshot(_read_json(self.state_path))
        if clean is None:
            raise ValueError("自升级状态文件形状不对")
        # 不能比 updated_at：秒级精度下同秒两次保存时间戳相同，
        # 陈旧快照会被误判为最新。直接比计数与历史内容。
        if (clean["consecutive_failures"] == snap.consecutive_failures
                and clean["max_consecutive_failures"]
                == snap.max_consecutive_failures
                and clean["history"] == snap.history):
            return
        snap.consecutive_failures = clean["consecutive_failures"]
        snap.max_consecutive_failures = clean["max_consecutive_failures"]
        snap.history = clean["history"]
        snap.updated_at = clean["updated_at"] or snap.updated_at

    def save(self, snap: StateSnapshot) -> None:
        _clean_snap(snap)
        snap.updated_at = _now()
        # 原子替换（唯一临时名）：旧固定 .tmp 名并发保存互相踩。
        atomic_write_json(self.state_path, snap.to_dict())

    def enter(self, snap: StateSnapshot, state: str, detail: str = "") -> StateSnapshot:
        with self._transition_lock():
            return self._enter_locked(snap, state, detail)

    def _enter_locked(self, snap, state, detail=""):
        self._refresh(snap)
        clean_state = state_token_or_none(state)
        if clean_state is None:
            raise ValueError("未知状态")
        clean_detail = state_detail_clean(detail)
        from src.dual_engine.selfupgrade_state import state_fact

        verdict = _verdict(_judge("enter", {
            "state": state_fact(clean_state),
            "detail_present": bool(clean_detail),
        }))
        if verdict.get("valid") is not True:
            raise ValueError(f"未知状态 {clean_state}")
        snap.state = clean_state
        if verdict.get("set_last_error") is True:
            snap.last_error = clean_detail
        snap.history.append({"at": _now(), "event": "enter", "state": clean_state, "detail": clean_detail})
        self.save(snap)
        self.journal({"event": "enter", "state": clean_state, "detail": clean_detail})
        return snap

    def success(self, snap: StateSnapshot, detail: str = "") -> StateSnapshot:
        with self._transition_lock():
            return self._success_locked(snap, detail)

    def _success_locked(self, snap, detail=""):
        self._refresh(snap)
        clean_detail = state_detail_clean(detail)
        verdict = _verdict(_judge("success", {}))
        snap.state = _verdict_state(verdict)
        snap.consecutive_failures = _counter(
            verdict.get("consecutive_failures"))
        snap.last_error = clean_detail
        snap.history.append({"at": _now(), "event": _verdict_event(verdict), "detail": clean_detail})
        self.save(snap)
        self.journal({"event": "success", "detail": clean_detail})
        return snap

    def failure(self, snap: StateSnapshot, detail: str) -> StateSnapshot:
        with self._transition_lock():
            return self._failure_locked(snap, detail)

    def _failure_locked(self, snap, detail):
        self._refresh(snap)
        clean_detail = state_detail_clean(detail)
        from src.dual_engine.selfupgrade_state import numeric_fact

        verdict = _verdict(_judge("failure", {
            "consecutive_failures": numeric_fact(snap.consecutive_failures),
            "max_consecutive_failures": numeric_fact(
                snap.max_consecutive_failures),
        }))
        snap.consecutive_failures = _counter(
            verdict.get("consecutive_failures"))
        snap.last_error = clean_detail
        snap.state = _verdict_state(verdict)
        event = _verdict_event(verdict)
        snap.history.append({"at": _now(), "event": event, "detail": clean_detail})
        self.save(snap)
        self.journal({"event": event, "failures": snap.consecutive_failures, "detail": clean_detail})
        return snap

    def unlock(self, snap: StateSnapshot, reason: str) -> StateSnapshot:
        with self._transition_lock():
            return self._unlock_locked(snap, reason)

    def _unlock_locked(self, snap, reason):
        self._refresh(snap)
        clean_reason = state_detail_clean(reason)
        verdict = _verdict(_judge("unlock", {
            "reason_present": bool(clean_reason),
        }))
        if verdict.get("valid") is not True or not clean_reason:
            raise ValueError("解锁必须写明理由")
        snap.state = _verdict_state(verdict)
        snap.consecutive_failures = _counter(
            verdict.get("consecutive_failures"))
        snap.last_error = ""
        snap.history.append({"at": _now(), "event": _verdict_event(verdict), "detail": clean_reason})
        self.save(snap)
        self.journal({"event": "unlock", "reason": clean_reason})
        return snap

    # ---------------------------------------------------------------- 已知可用版本
    def known_good(self) -> dict[str, Any] | None:
        if not self.known_good_path.is_file():
            return None
        try:
            data = json.loads(
                self.known_good_path.read_text(encoding="utf-8-sig"))
        except (OSError, ValueError):
            return None
        return clean_known_good(data)

    def set_known_good(self, record: dict[str, Any]) -> None:
        payload = dict(record) if type(record) is dict else {}
        payload.setdefault("recorded_at", _now())
        clean = clean_known_good(payload)
        if clean is None:
            raise ValueError("known-good 记录形状不对")
        atomic_write_json(self.known_good_path, clean)
        self.journal({"event": "known_good", **clean})

    # ---------------------------------------------------------------- 审计日志
    def journal(self, record: dict[str, Any]) -> None:
        # 哈希链追加是读尾行 prev→算链→追加的 RMW：无锁时两个
        # 进程读到同一 prev，链分叉且后写行 prev 指向不存在的父。
        with exclusive_file_lock(
                f"{self.journal_path}.lock", description="自升级日志"):
            prev = ""
            if self.journal_path.is_file():
                # Bounded tail read: a huge/tampered journal must
                # not be loaded whole just to find the chain head.
                with open(self.journal_path, "rb") as handle:
                    handle.seek(0, os.SEEK_END)
                    size = handle.tell()
                    handle.seek(max(0, size - 65536))
                    tail = handle.read().decode(
                        "utf-8-sig", errors="replace")
                lines = [ln for ln in tail.splitlines() if ln.strip()]
                if lines:
                    try:
                        last = json.loads(lines[-1])
                    except ValueError:
                        last = None
                    candidate = (last.get("line_sha256", "")
                                 if type(last) is dict else "")
                    if type(candidate) is str and re.fullmatch(
                            r"[0-9a-f]{64}", candidate):
                        prev = candidate
            body = clean_journal_record(record)
            body.setdefault("at", _now())
            body["prev"] = prev
            body["line_sha256"] = sha256_bytes(
                canonical_json(body).encode("utf-8"))
            with open(self.journal_path, "a", encoding="utf-8") as handle:
                handle.write(canonical_json(body) + "\n")
                handle.flush()
                os.fsync(handle.fileno())
