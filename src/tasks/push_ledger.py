"""推送台账读写唯一权威（backend-five10 分片D 收敛）。

alert_push 与 approval_push 此前各写一份逐字相同的 _load_ledger /
_save_ledger（仅台账文件不同）。本模块是唯一实现；两处保留原名委托，
各自的 ``_ledger_path()`` 仍是路径权威（测试 monkeypatch 面不变）。
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict


def load_push_ledger(path: Path) -> Dict[str, Any]:
    """读台账；不存在/损坏/非 dict 按空账处理（不炸推送）。"""
    try:
        loaded = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(loaded, dict):
            loaded.setdefault("entries", {})
            return loaded
    except Exception:  # noqa: BLE001 - 台账不存在/损坏按空账处理
        pass
    return {"entries": {}}


def save_push_ledger(path: Path, ledger: Dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(ledger, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(path)
