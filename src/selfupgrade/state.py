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
import math
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from src.common.atomic_write import (
    atomic_write_json,
    exclusive_file_lock,
)

from .manifest import canonical_json, sha256_bytes
from src._time import utc_now_iso_aware_seconds as _now


def _judge(method: str, params: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine import selfupgrade_state as contract

    return contract.default_client().call(
        method, contract.GLOBAL_SPACE, params)


def _counter(value: Any) -> int | float:
    # 非有限计数以字符串回传（JSON 载不了 nan/inf）；整数值回 int，
    # 与旧 Python int 计数落盘形态一致。
    if value == "nan":
        return math.nan
    if value == "inf":
        return math.inf
    if value == "-inf":
        return -math.inf
    number = float(value)
    return int(number) if number.is_integer() else number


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
        return {
            "state": self.state,
            "consecutive_failures": self.consecutive_failures,
            "max_consecutive_failures": self.max_consecutive_failures,
            "attempt_id": self.attempt_id,
            "last_error": self.last_error,
            "updated_at": self.updated_at,
            "history": self.history[-50:],
        }


class StateStore:
    def __init__(self, root: Path):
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
        data = json.loads(self.state_path.read_text(encoding="utf-8-sig"))
        snap = StateSnapshot(
            state=data.get("state", "IDLE"),
            consecutive_failures=int(data.get("consecutive_failures", 0)),
            max_consecutive_failures=int(data.get("max_consecutive_failures", 3)),
            attempt_id=data.get("attempt_id", ""),
            last_error=data.get("last_error", ""),
            updated_at=data.get("updated_at", ""),
            history=list(data.get("history", [])),
        )
        # 崩溃恢复判定在 TS 核心：上次停在瞬态按一次失败处理。
        from src.dual_engine.selfupgrade_state import numeric_fact, state_fact

        verdict = _judge("recover", {
            "state": state_fact(snap.state),
            "consecutive_failures": numeric_fact(snap.consecutive_failures),
            "max_consecutive_failures": numeric_fact(
                snap.max_consecutive_failures),
        })
        if verdict["recovered"]:
            snap.consecutive_failures = _counter(
                verdict["consecutive_failures"])
            snap.last_error = f"检测到上次未完成的 {snap.state}，按失败计"
            snap.state = verdict["state"]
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
        """
        if not self.state_path.is_file():
            return
        try:
            data = json.loads(
                self.state_path.read_text(encoding="utf-8-sig"))
        except (OSError, ValueError):
            return
        if not isinstance(data, dict):
            return
        # 不能比 updated_at：秒级精度下同秒两次保存时间戳相同，
        # 陈旧快照会被误判为最新。直接比计数与历史内容。
        history = data.get("history")
        disk_history = list(history) if isinstance(history, list) else None
        disk_failures = int(data.get(
            "consecutive_failures", snap.consecutive_failures))
        disk_max = int(data.get(
            "max_consecutive_failures", snap.max_consecutive_failures))
        if (disk_failures == snap.consecutive_failures
                and disk_max == snap.max_consecutive_failures
                and disk_history == snap.history):
            return
        snap.consecutive_failures = disk_failures
        snap.max_consecutive_failures = disk_max
        if disk_history is not None:
            snap.history = disk_history
        snap.updated_at = data.get("updated_at", snap.updated_at)

    def save(self, snap: StateSnapshot) -> None:
        snap.updated_at = _now()
        # 原子替换（唯一临时名）：旧固定 .tmp 名并发保存互相踩。
        atomic_write_json(self.state_path, snap.to_dict())

    def enter(self, snap: StateSnapshot, state: str, detail: str = "") -> StateSnapshot:
        with self._transition_lock():
            return self._enter_locked(snap, state, detail)

    def _enter_locked(self, snap, state, detail=""):
        self._refresh(snap)
        from src.dual_engine.selfupgrade_state import state_fact

        verdict = _judge("enter", {
            "state": state_fact(state),
            "detail_present": bool(detail),
        })
        if not verdict["valid"]:
            raise ValueError(f"未知状态 {state}")
        snap.state = state
        if verdict["set_last_error"]:
            snap.last_error = detail
        snap.history.append({"at": _now(), "event": "enter", "state": state, "detail": detail})
        self.save(snap)
        self.journal({"event": "enter", "state": state, "detail": detail})
        return snap

    def success(self, snap: StateSnapshot, detail: str = "") -> StateSnapshot:
        with self._transition_lock():
            return self._success_locked(snap, detail)

    def _success_locked(self, snap, detail=""):
        self._refresh(snap)
        verdict = _judge("success", {})
        snap.state = verdict["state"]
        snap.consecutive_failures = _counter(verdict["consecutive_failures"])
        snap.last_error = detail
        snap.history.append({"at": _now(), "event": verdict["event"], "detail": detail})
        self.save(snap)
        self.journal({"event": "success", "detail": detail})
        return snap

    def failure(self, snap: StateSnapshot, detail: str) -> StateSnapshot:
        with self._transition_lock():
            return self._failure_locked(snap, detail)

    def _failure_locked(self, snap, detail):
        self._refresh(snap)
        from src.dual_engine.selfupgrade_state import numeric_fact

        verdict = _judge("failure", {
            "consecutive_failures": numeric_fact(snap.consecutive_failures),
            "max_consecutive_failures": numeric_fact(
                snap.max_consecutive_failures),
        })
        snap.consecutive_failures = _counter(verdict["consecutive_failures"])
        snap.last_error = detail
        snap.state = verdict["state"]
        event = verdict["event"]
        snap.history.append({"at": _now(), "event": event, "detail": detail})
        self.save(snap)
        self.journal({"event": event, "failures": snap.consecutive_failures, "detail": detail})
        return snap

    def unlock(self, snap: StateSnapshot, reason: str) -> StateSnapshot:
        with self._transition_lock():
            return self._unlock_locked(snap, reason)

    def _unlock_locked(self, snap, reason):
        self._refresh(snap)
        verdict = _judge("unlock", {
            "reason_present": bool(reason.strip()),
        })
        if not verdict["valid"]:
            raise ValueError("解锁必须写明理由")
        snap.state = verdict["state"]
        snap.consecutive_failures = _counter(verdict["consecutive_failures"])
        snap.last_error = ""
        snap.history.append({"at": _now(), "event": verdict["event"], "detail": reason})
        self.save(snap)
        self.journal({"event": "unlock", "reason": reason})
        return snap

    # ---------------------------------------------------------------- 已知可用版本
    def known_good(self) -> dict[str, Any] | None:
        if not self.known_good_path.is_file():
            return None
        return json.loads(self.known_good_path.read_text(encoding="utf-8-sig"))

    def set_known_good(self, record: dict[str, Any]) -> None:
        payload = dict(record)
        payload.setdefault("recorded_at", _now())
        atomic_write_json(self.known_good_path, payload)
        self.journal({"event": "known_good", **payload})

    # ---------------------------------------------------------------- 审计日志
    def journal(self, record: dict[str, Any]) -> None:
        # 哈希链追加是读尾行 prev→算链→追加的 RMW：无锁时两个
        # 进程读到同一 prev，链分叉且后写行 prev 指向不存在的父。
        with exclusive_file_lock(
                f"{self.journal_path}.lock", description="自升级日志"):
            prev = ""
            if self.journal_path.is_file():
                lines = [ln for ln in self.journal_path.read_text(encoding="utf-8-sig").splitlines() if ln.strip()]
                if lines:
                    try:
                        prev = json.loads(lines[-1]).get("line_sha256", "")
                    except json.JSONDecodeError:
                        prev = ""
            body = dict(record)
            body.setdefault("at", _now())
            body["prev"] = prev
            body["line_sha256"] = sha256_bytes(
                canonical_json(body).encode("utf-8"))
            with open(self.journal_path, "a", encoding="utf-8") as handle:
                handle.write(canonical_json(body) + "\n")
                handle.flush()
                os.fsync(handle.fileno())
