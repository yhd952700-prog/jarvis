"""按日报告存档唯一权威（backend-five14 分片 C）。

此前 content_patrol / morning_brief / daily_summary 三处各写一份
逐字相同的按日存档（``YYYY-MM-DD.md`` + ``runs.jsonl``：save /
load / list_dates / record_run / list_runs，daily_summary 缺
list_runs）。本类是唯一实现；子类只保留各自的默认目录解析
（``default_archive_dir`` 模块全局，monkeypatch 面不变）与历史
方法名别名（save_report / save_brief 等指向同一函数对象）。

判定唯一权威是 TS 核心
``sidecar/src/dated-archive-judgement.ts``
（双引擎 238A 真移植，判定形态 Paperclip MIT
validators，IPC ``archive.dated``，global_legacy
信封）：root/default_dir 优先序与缺失拒绝、
load/list_dates/list_runs 存在门、list_dates
文件过滤、list_runs 空行/坏 JSON 行跳过与
limit 尾切片。此前 Python 判定已删，本模块只做
分阶段探针适配保旧序短路。typed facts 进 IPC
（在位/存在/空行/解析成败布尔、候选索引、行数
与 limit 整数串），日期/报告文本/记录原文/路径
不进 IPC 本地回填；文件读写与 JSON 编解码执行
留 Python 探针。核心不可用上抛 fail-closed，
绝不本地编造判定。冷路径（每日巡检/晨报/日报
存档）。

怪癖保：root 在位时 default_dir 永不调用；
runs 文件缺失时 limit 永不探针；空行与坏 JSON
行静默跳过、其余解析异常原位上抛；limit=0
返回全表、负 limit 从头丢行（``rows[-limit:]``）。
"""

from __future__ import annotations

import json
import operator
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

from src.common.atomic_write import (
    atomic_write_text, exclusive_file_lock, read_bounded_text)

__all__ = ["DatedArchive"]


def _judge(params: dict[str, Any],
           errors: dict[str, BaseException]) -> dict[str, Any]:
    from src.dual_engine.dated_archive_judgement import (
        GLOBAL_SPACE,
        judge,
    )

    verdict = judge("dated_archive", GLOBAL_SPACE, params)
    if verdict.get("action") == "raise":
        source = str(verdict.get("source"))
        if source in errors:
            raise errors[source]
        raise TypeError(
            f"dated archive probe {source} failed "
            "without a captured error")
    return verdict


class DatedArchive:
    """``YYYY-MM-DD.md`` 按日存档 + ``runs.jsonl`` 运行记录。"""

    def __init__(
        self,
        root: Optional[Path] = None,
        default_dir: Optional[Callable[[], Path]] = None,
    ) -> None:
        verdict = _judge(
            {"phase": "init",
             "root_present": root is not None,
             "default_present": default_dir is not None},
            {})
        if verdict.get("action") == "use_root":
            self.root = Path(root)  # type: ignore[arg-type]
        elif verdict.get("action") == "use_default":
            self.root = Path(default_dir())  # type: ignore[misc]
        else:
            raise ValueError("DatedArchive 需要 root 或 default_dir")

    def save(self, date_str: str, text: str) -> Path:
        from src.common.retention_value import archive_segment_or_none
        segment = archive_segment_or_none(date_str)
        if segment is None or not isinstance(text, str):
            raise ValueError("dated archive date/text shape invalid")
        _judge({"phase": "save"}, {})
        self.root.mkdir(parents=True, exist_ok=True)
        path = self.root / f"{segment}.md"
        # 整值覆盖原子替换：同日并发重跑不撕裂、读者不见半份报告。
        with exclusive_file_lock(f"{path}.lock", description="按日存档"):
            atomic_write_text(path, text)
        return path

    def load(self, date_str: str) -> Optional[str]:
        from src.common.retention_value import archive_segment_or_none
        segment = archive_segment_or_none(date_str)
        if segment is None:
            raise ValueError("dated archive date shape invalid")
        errors: dict[str, BaseException] = {}
        path: Any = None
        exists: Any = None
        try:
            path = self.root / f"{segment}.md"
            exists = bool(path.exists())
        except BaseException as exc:  # noqa: BLE001 - TS selects
            errors["load_probe"] = exc
        verdict = _judge(
            {"phase": "load", "exists": exists,
             "error_source": "load_probe" if errors else None},
            errors)
        if verdict.get("action") == "return_none":
            return None
        return read_bounded_text(path)

    def list_dates(self) -> List[str]:
        errors: dict[str, BaseException] = {}
        exists: Any = None
        try:
            exists = bool(self.root.exists())
        except BaseException as exc:  # noqa: BLE001 - TS selects
            errors["list_dates_probe"] = exc
        verdict = _judge(
            {"phase": "list_dates", "exists": exists,
             "error_source":
                 "list_dates_probe" if errors else None},
            errors)
        if verdict.get("action") == "return_empty":
            return []
        stems: list[Any] = []
        rows: list[dict[str, Any]] = []
        errors = {}
        for index, candidate in enumerate(self.root.glob("*.md")):
            row: dict[str, Any] = {"is_file": None,
                                   "error_source": None}
            stem: Any = None
            try:
                row["is_file"] = bool(candidate.is_file())
                if row["is_file"]:
                    stem = candidate.stem
            except BaseException as exc:  # noqa: BLE001 - TS
                source = f"date_candidate_{index}"
                errors[source] = exc
                row["error_source"] = source
                rows.append(row)
                stems.append(stem)
                break
            rows.append(row)
            stems.append(stem)
        verdict = _judge(
            {"phase": "select_dates", "rows": rows}, errors)
        indices = verdict.get("indices") or []
        return sorted(stems[index] for index in indices)

    def record_run(self, record: Dict[str, Any]) -> Path:
        if not isinstance(record, dict):
            raise ValueError("dated archive run record must be a dict")
        try:
            line = json.dumps(record, ensure_ascii=False,
                              allow_nan=False)
        except (TypeError, ValueError) as exc:
            raise ValueError(
                "dated archive run record must be finite JSON") from exc
        if len(line) > 1_000_000:
            raise ValueError("dated archive run record too large")
        _judge({"phase": "record_run"}, {})
        self.root.mkdir(parents=True, exist_ok=True)
        path = self.root / "runs.jsonl"
        # 与 data_retention 的 runs.jsonl 过期重写共用同一把锁：
        # 重写是读全量→过滤→整份覆盖，无锁时并发追加会被覆盖丢行。
        with exclusive_file_lock(f"{path}.lock", description="运行记录"):
            with path.open("a", encoding="utf-8") as handle:
                handle.write(line + "\n")
                handle.flush()
        return path

    def list_runs(self, limit: int = 50) -> List[Dict[str, Any]]:
        errors: dict[str, BaseException] = {}
        path: Any = None
        exists: Any = None
        try:
            path = self.root / "runs.jsonl"
            exists = bool(path.exists())
        except BaseException as exc:  # noqa: BLE001 - TS selects
            errors["list_runs_probe"] = exc
        verdict = _judge(
            {"phase": "list_runs", "exists": exists,
             "error_source":
                 "list_runs_probe" if errors else None},
            errors)
        if verdict.get("action") == "return_empty":
            return []
        parsed: list[Any] = []
        rows: list[dict[str, Any]] = []
        errors = {}
        lines = read_bounded_text(path).splitlines()
        for index, line in enumerate(lines):
            row: dict[str, Any] = {"blank": None,
                                   "parse_ok": None,
                                   "error_kind": None,
                                   "error_source": None,
                                   "row_source": None}
            value: Any = None
            try:
                stripped = line.strip()
                row["blank"] = not stripped
                if not row["blank"]:
                    value = json.loads(stripped)
                    row["parse_ok"] = True
            except BaseException as exc:  # noqa: BLE001 - TS
                row["parse_ok"] = False
                if isinstance(exc, json.JSONDecodeError):
                    row["error_kind"] = "json"
                else:
                    source = f"run_line_{index}"
                    errors[source] = exc
                    row["error_kind"] = "other"
                    row["row_source"] = source
                    rows.append(row)
                    parsed.append(value)
                    break
            rows.append(row)
            parsed.append(value)
        verdict = _judge(
            {"phase": "select_runs", "rows": rows}, errors)
        indices = verdict.get("indices") or []
        selected = [parsed[index] for index in indices]
        errors = {}
        neg: Any = None
        neg_value: Any = None
        neg_kind = "int"
        try:
            neg = -limit
            if type(neg) is int:
                neg_value = neg
            elif hasattr(type(neg), "__index__"):
                neg_value = operator.index(neg)
            else:
                neg_kind = "bad"
        except BaseException as exc:  # noqa: BLE001 - TS selects
            errors["limit_probe"] = exc
        verdict = _judge(
            {"phase": "limit", "count": len(selected),
             "neg": str(neg_value) if neg_value is not None else "0",
             "neg_kind": neg_kind,
             "error_source":
                 "limit_probe" if errors else None},
            errors)
        if verdict.get("action") == "raise_slice":
            # Reproduce the legacy slice error in place.
            return selected[neg:]
        return selected[int(verdict.get("start") or 0):]
