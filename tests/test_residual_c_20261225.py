"""补丁重叠复核 C 片残留清理守卫（2026-12-25）。

扫描证据（基线 ab96c32a5）：
- src 全模块导入图：零引用候选仅 bootstrap_log（相对导入在用）与
  sre.scaling.scaling（测试可达能力面），无可安全删的死模块。
- AST 全扫 src+scripts 重复定义/重复字典键/重复字面清单：仅
  compliance __all__ 三处重复登记 + i18n_coverage 一处重复键。
- compliance __all__ 含未导入的 AuditSeverity（包内无此名、无
  __getattr__），``from src.compliance import *`` 必抛 AttributeError；
  ControlImplementationStatus 已导入再导出却不在 __all__。
- self_improve 两处登记字面仍指已删 console-src 树
  （test_old_console_removed 钉住其缺席）。
- scripts/e13_keyboard_walk.py、e14_memory_check.py、
  w5_frontend_check.py 为历史波次探针，硬编码已不存在的 worktree
  路径且探已删 console/，全仓仅 FRONTEND-CANON.md 历史记录提及，
  CI/打包/配置零引用。
"""
from __future__ import annotations

import ast
import collections
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_compliance_all_unique_and_star_importable():
    import src.compliance as compliance

    dup = [k for k, c in collections.Counter(compliance.__all__).items() if c > 1]
    assert dup == []
    namespace: dict = {}
    exec("from src.compliance import *", namespace)  # noqa: S102 - 守卫本体
    for name in compliance.__all__:
        assert name in namespace, name
    assert "ControlImplementationStatus" in compliance.__all__
    assert "AuditSeverity" not in compliance.__all__


def test_i18n_coverage_no_duplicate_dict_keys():
    tree = ast.parse((ROOT / "scripts/i18n_coverage.py").read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, ast.Dict):
            keys = [k.value for k in node.keys
                    if isinstance(k, ast.Constant) and isinstance(k.value, str)]
            dup = [k for k, c in collections.Counter(keys).items() if c > 1]
            assert dup == [], f"line {node.lineno}: {dup}"


def test_self_improve_no_deleted_console_src_literals():
    for rel in ("scripts/self_improve/models.py",
                "scripts/self_improve/collectors_ops.py"):
        assert "console-src" not in (ROOT / rel).read_text(encoding="utf-8"), rel


def test_stale_wave_probe_scripts_removed():
    for rel in ("scripts/e13_keyboard_walk.py",
                "scripts/e14_memory_check.py",
                "scripts/w5_frontend_check.py"):
        assert not (ROOT / rel).exists(), rel
