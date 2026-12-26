"""Runner 检查点：每 N 项持久化一次，崩溃后精确续跑。

两个落点，共用同一套语义（损坏/缺失 → 显式报错，绝不静默从头重做）：

1. **执行 journal 检查点**（`src/kernels/execution/_journal.py`）：
   每 N 个 ``task_completed`` 落一个水位行（水位 seq + 已完成数 + 已完成
   任务名排序 sha256），`ExecutionEngine` 在任务完成处写、在续跑入口校验。
2. **本模块的 `CheckpointedBatch`**：通用的顺序批处理驱动（输出 JSONL +
   `<out>.checkpoint.json`）。给没有 journal 的长批处理用 —— 例如一次跑
   几千行的离线 runner。输出行逐行 flush + fsync，检查点每 N 项原子写
   （tmp + os.replace + 文件/目录 fsync）。

精确续跑的含义（写测试证明）：`kill -9` 中途杀 → 续跑后输出与一次跑通
**逐行一致**（顺序处理保证顺序确定）；已完成的不重做、未完成的补做、
总数一致；检查点损坏/缺失时报 `CheckpointCorruptError` /
`CheckpointMissingError`，显式调 `rebuild_checkpoint()` 从输出文件
（真源）重建后才能续跑 —— 重建丢不了已完成的、也发明不出没做过的。

`kill -9` 与断电的区别：进程被杀不会丢已 fsync / 已进 OS 页缓存的写，
所以逐行 fsync + 原子检查点足以覆盖 kill -9 与主机重启；断电级耐久
不在本模块承诺内（与 journal 的 DELETE + NORMAL 同口径）。
"""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence

from src._time import utc_now_iso_aware as _utc_now_iso
from src.common.atomic_write import exclusive_file_lock
from src.common.checkpoint_value import (
    checkpoint_payload_or_none, item_id_or_none, lock_timeout_or_none,
    result_or_none, scope_or_none)
from src.common.journal_value import checkpoint_interval_or_none
from src.kernels.execution._journal import (
    CheckpointCorruptError,
    CheckpointMissingError,
    completed_sha256,
)

__all__ = [
    "CheckpointCorruptError",
    "CheckpointMissingError",
    "CheckpointedBatch",
    "DEFAULT_CHECKPOINT_INTERVAL",
    "checkpoint_interval_from_env",
]

#: 默认检查点间隔：每完成 100 项持久化一次水位。
DEFAULT_CHECKPOINT_INTERVAL = 100

_CHECKPOINT_VERSION = 1


def checkpoint_interval_from_env(default: int = DEFAULT_CHECKPOINT_INTERVAL) -> int:
    """Read the checkpoint interval from ``JARVIS_CHECKPOINT_INTERVAL``.

    Invalid values (non-integer, < 1) fall back to ``default`` — a bad env
    var must never crash a worker start.
    """
    fallback = checkpoint_interval_or_none(default) or \
        DEFAULT_CHECKPOINT_INTERVAL
    raw = (os.environ.get("JARVIS_CHECKPOINT_INTERVAL") or "").strip()
    if not raw:
        return fallback
    try:
        value = int(raw)
    except ValueError:
        return fallback
    return checkpoint_interval_or_none(value) or fallback


def _fsync_file(path: Path) -> None:
    fd = os.open(path, os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def _fsync_dir(path: Path) -> None:
    try:
        fd = os.open(path, os.O_RDONLY)
    except OSError:
        return
    try:
        os.fsync(fd)
    except OSError:
        pass
    finally:
        os.close(fd)


class CheckpointedBatch:
    """顺序批处理 + 每 N 项检查点，`kill -9` 后可精确续跑。

    用法::

        batch = CheckpointedBatch(output_path="out.jsonl", interval=100)
        batch.run(["a", "b", "c"], work=lambda item_id: {"ok": True})
        # ... 进程被 kill -9 ...
        batch = CheckpointedBatch(output_path="out.jsonl", interval=100)
        batch.run(["a", "b", "c"], work=...)   # 已完成的跳过，只补未完成的

    ``work`` 对每个未完成项恰好调用一次（同一进程内）；跨进程的「恰好一次」
    由输出文件 + 检查点共同保证：已落盘的行即已完成，续跑时按 id 去重。
    ``work`` 本身若有外部副作用，调用方须自备幂等键（journal 的
    ``claim_idempotency`` 就是为此准备的）；本驱动只保证「输出行不丢不重」。

    检查点文件内容：版本 / scope / 间隔 / 已完成数 / 已完成 id 排序 sha256 /
    最后一项 id / 输出文件字节数 / 更新时间。校验时从输出文件重算三项
    （行数、id 哈希、字节数）逐一比对 —— 任一不符即
    `CheckpointCorruptError`，绝不按损坏的水位续跑。
    """

    def __init__(
        self,
        output_path: str,
        checkpoint_path: Optional[str] = None,
        *,
        interval: int = DEFAULT_CHECKPOINT_INTERVAL,
        scope: str = "batch",
        lock_timeout_seconds: float = 3600.0,
    ) -> None:
        judged_interval = checkpoint_interval_or_none(interval)
        if judged_interval is None:
            raise ValueError(
                f"checkpoint interval must be a true int >= 1, "
                f"got {interval!r}")
        judged_scope = scope_or_none(scope)
        if judged_scope is None:
            raise ValueError(f"checkpoint scope invalid: {scope!r}")
        judged_timeout = lock_timeout_or_none(lock_timeout_seconds)
        if judged_timeout is None:
            raise ValueError(
                f"lock timeout invalid: {lock_timeout_seconds!r}")
        if not isinstance(output_path, (str, os.PathLike)) \
                or not str(output_path):
            raise ValueError(f"output path invalid: {output_path!r}")
        if checkpoint_path is not None and (
                not isinstance(checkpoint_path, (str, os.PathLike))
                or not str(checkpoint_path)):
            raise ValueError(
                f"checkpoint path invalid: {checkpoint_path!r}")
        self.output_path = Path(output_path)
        self.checkpoint_path = (
            Path(checkpoint_path)
            if checkpoint_path
            else Path(str(output_path) + ".checkpoint.json")
        )
        self.interval = judged_interval
        self.scope = judged_scope
        self.lock_timeout_seconds = judged_timeout

    # -- output file -----------------------------------------------------

    def _read_output(self) -> List[Dict[str, Any]]:
        """Read all valid output lines. A corrupt line fails closed."""
        if not self.output_path.exists():
            return []
        records: List[Dict[str, Any]] = []
        with open(self.output_path, "r", encoding="utf-8") as f:
            for lineno, line in enumerate(f, start=1):
                line = line.strip()
                if not line:
                    continue
                try:
                    rec = json.loads(line)
                except ValueError as exc:
                    raise CheckpointCorruptError(
                        f"output {self.output_path} line {lineno} is not valid "
                        f"JSON ({exc}); refusing to resume past it — inspect "
                        "the line before rebuilding"
                    ) from exc
                if not isinstance(rec, dict) \
                        or item_id_or_none(rec.get("id")) is None:
                    raise CheckpointCorruptError(
                        f"output {self.output_path} line {lineno} has no "
                        "valid 'id'; refusing to resume past it"
                    )
                records.append(rec)
        return records

    @staticmethod
    def _ids_hash(records: Sequence[Dict[str, Any]]) -> str:
        return completed_sha256(r["id"] for r in records)

    def _checkpoint_payload(self, records: Sequence[Dict[str, Any]]) -> Dict[str, Any]:
        return {
            "version": _CHECKPOINT_VERSION,
            "scope": self.scope,
            "interval": self.interval,
            "completed_count": len(records),
            "completed_ids_sha256": self._ids_hash(records),
            "last_id": records[-1]["id"] if records else None,
            "output_bytes": self.output_path.stat().st_size if self.output_path.exists() else 0,
            "updated_at": _utc_now_iso(),
        }

    def _write_checkpoint(self, records: Sequence[Dict[str, Any]]) -> Dict[str, Any]:
        """Atomically write the checkpoint file (tmp + replace + fsync)."""
        payload = self._checkpoint_payload(records)
        tmp = self.checkpoint_path.with_suffix(".tmp")
        self.checkpoint_path.parent.mkdir(parents=True, exist_ok=True)
        with open(tmp, "w", encoding="utf-8") as f:
            f.write(json.dumps(payload, ensure_ascii=False, sort_keys=True) + "\n")
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, self.checkpoint_path)
        _fsync_dir(self.checkpoint_path.parent)
        return payload

    def _load_checkpoint(self) -> Optional[Dict[str, Any]]:
        if not self.checkpoint_path.exists():
            return None
        try:
            with open(self.checkpoint_path, "r", encoding="utf-8") as f:
                payload = json.load(f)
        except (ValueError, OSError) as exc:
            raise CheckpointCorruptError(
                f"checkpoint {self.checkpoint_path} is unreadable ({exc}); "
                "refusing to resume — rebuild it from the output file first"
            ) from exc
        judged = checkpoint_payload_or_none(payload, scope=self.scope)
        if judged is None:
            raise CheckpointCorruptError(
                f"checkpoint {self.checkpoint_path} shape/scope invalid "
                f"({payload.get('version') if isinstance(payload, dict) else type(payload)}); "
                "refusing to resume — rebuild it from the output file first"
            )
        return judged

    # -- verify / rebuild --------------------------------------------------

    def verify(self) -> Optional[Dict[str, Any]]:
        """Verify the checkpoint against the output file; return it, or None.

        Raises `CheckpointCorruptError` on any mismatch, and
        `CheckpointMissingError` when the output has rows but no checkpoint
        file exists. A checkpoint without an output file is corrupt. No
        checkpoint and no output is a fresh start (returns None).
        """
        records = self._read_output()
        payload = self._load_checkpoint()
        if payload is None:
            if records:
                raise CheckpointMissingError(
                    f"output {self.output_path} has {len(records)} completed "
                    f"row(s) but checkpoint {self.checkpoint_path} is missing: "
                    "refusing to assume nothing was done; call "
                    "rebuild_checkpoint() first"
                )
            return None
        if not self.output_path.exists():
            raise CheckpointCorruptError(
                f"checkpoint {self.checkpoint_path} exists but output "
                f"{self.output_path} is missing; refusing to resume"
            )
        problems = []
        if payload.get("completed_count") != len(records):
            problems.append(
                f"count: checkpoint {payload.get('completed_count')} vs output {len(records)}"
            )
        if payload.get("completed_ids_sha256") != self._ids_hash(records):
            problems.append("completed_ids_sha256 mismatch")
        if payload.get("output_bytes") != self.output_path.stat().st_size:
            problems.append(
                f"output_bytes: checkpoint {payload.get('output_bytes')} vs "
                f"file {self.output_path.stat().st_size}"
            )
        if problems:
            raise CheckpointCorruptError(
                f"checkpoint {self.checkpoint_path} disagrees with output "
                f"{self.output_path} ({'; '.join(problems)}); refusing to "
                "resume past it — rebuild it from the output file first"
            )
        return payload

    def rebuild_checkpoint(self) -> Dict[str, Any]:
        """Recompute the checkpoint from the output file and persist it.

        The explicit safe-rebuild path after a missing/corrupt checkpoint:
        the output file is the truth, so rebuilding from it loses nothing
        and invents nothing. A corrupt *output* line still fails closed
        (see `_read_output`) — rebuilding cannot guess which item that line was.
        """
        with exclusive_file_lock(
                f"{self.output_path}.lock",
                timeout=self.lock_timeout_seconds,
                description="批处理检查点"):
            records = self._read_output()
            return self._write_checkpoint(records)

    # -- run ---------------------------------------------------------------

    def run(
        self,
        items: Sequence[str],
        work: Callable[[str], Dict[str, Any]],
    ) -> List[Dict[str, Any]]:
        """Process ``items`` in order, skipping already-completed ids.

        Returns all output records in file order (old + newly appended).
        Raises `CheckpointMissingError` / `CheckpointCorruptError` before
        doing any work when the stored state does not verify.

        Whole run under a cross-process lock (append-sweep): two runners
        on the same output both read the same done-set, redo the same
        items and append duplicate ids (then every later resume refuses
        as corrupt). The second runner waits, re-reads, and skips what
        the first completed. A killed holder releases via the kernel.
        """
        self.output_path.parent.mkdir(parents=True, exist_ok=True)
        with exclusive_file_lock(
                f"{self.output_path}.lock",
                timeout=self.lock_timeout_seconds,
                description="批处理检查点"):
            return self._run_locked(items, work)

    def _run_locked(
        self,
        items: Sequence[str],
        work: Callable[[str], Dict[str, Any]],
    ) -> List[Dict[str, Any]]:
        self.verify()
        records = self._read_output()
        done = {r["id"] for r in records}
        if len(done) != len(records):
            raise CheckpointCorruptError(
                f"output {self.output_path} contains duplicate ids "
                f"({len(records)} rows, {len(done)} unique); refusing to resume"
            )
        if isinstance(items, (str, bytes)) or items is None:
            raise ValueError("items must be a sequence of item ids")
        judged_items = []
        for raw_id in items:
            judged_id = item_id_or_none(raw_id)
            if judged_id is None:
                raise ValueError(f"item id invalid: {raw_id!r}")
            judged_items.append(judged_id)
        with open(self.output_path, "a", encoding="utf-8") as f:
            for item_id in judged_items:
                if item_id in done:
                    continue
                result = result_or_none(work(item_id))
                if result is None:
                    # Checkpoint what is already durable before
                    # refusing, so resume never reads corrupt.
                    if records:
                        self._write_checkpoint(records)
                    raise ValueError(
                        f"work({item_id!r}) must return a JSON-native "
                        "bounded dict"
                    )
                line = {"id": item_id, "result": result}
                f.write(json.dumps(line, ensure_ascii=False) + "\n")
                f.flush()
                os.fsync(f.fileno())
                records.append(line)
                done.add(item_id)
                if len(records) % self.interval == 0:
                    self._write_checkpoint(records)
        if records:
            self._write_checkpoint(records)
        return records


def batch_sha256(records: Sequence[Dict[str, Any]]) -> str:
    """Hash of output-record ids, for tests comparing two runs line by line."""
    return hashlib.sha256(
        "\n".join(json.dumps(r, ensure_ascii=False, sort_keys=True) for r in records).encode(
            "utf-8"
        )
    ).hexdigest()
