"""按日报告存档唯一权威（backend-five14 分片 C）。

此前 content_patrol / morning_brief / daily_summary 三处各写一份
逐字相同的按日存档（``YYYY-MM-DD.md`` + ``runs.jsonl``：save /
load / list_dates / record_run / list_runs，daily_summary 缺
list_runs）。本类是唯一实现；子类只保留各自的默认目录解析
（``default_archive_dir`` 模块全局，monkeypatch 面不变）与历史
方法名别名（save_report / save_brief 等指向同一函数对象）。
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

__all__ = ["DatedArchive"]


class DatedArchive:
    """``YYYY-MM-DD.md`` 按日存档 + ``runs.jsonl`` 运行记录。"""

    def __init__(
        self,
        root: Optional[Path] = None,
        default_dir: Optional[Callable[[], Path]] = None,
    ) -> None:
        if root is not None:
            self.root = Path(root)
        elif default_dir is not None:
            self.root = Path(default_dir())
        else:  # pragma: no cover - 子类必传 default_dir
            raise ValueError("DatedArchive 需要 root 或 default_dir")

    def save(self, date_str: str, text: str) -> Path:
        self.root.mkdir(parents=True, exist_ok=True)
        path = self.root / f"{date_str}.md"
        path.write_text(text, encoding="utf-8")
        return path

    def load(self, date_str: str) -> Optional[str]:
        path = self.root / f"{date_str}.md"
        if not path.exists():
            return None
        return path.read_text(encoding="utf-8")

    def list_dates(self) -> List[str]:
        if not self.root.exists():
            return []
        return sorted(
            path.stem for path in self.root.glob("*.md") if path.is_file()
        )

    def record_run(self, record: Dict[str, Any]) -> Path:
        self.root.mkdir(parents=True, exist_ok=True)
        path = self.root / "runs.jsonl"
        with path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(record, ensure_ascii=False) + "\n")
        return path

    def list_runs(self, limit: int = 50) -> List[Dict[str, Any]]:
        path = self.root / "runs.jsonl"
        if not path.exists():
            return []
        rows: List[Dict[str, Any]] = []
        for line in path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError:
                continue
        return rows[-limit:]
