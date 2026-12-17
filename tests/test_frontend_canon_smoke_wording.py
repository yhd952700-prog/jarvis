"""口径守卫：FRONTEND-CANON 现行节与 smoke_release_ui 零账号四屏口径一致。

根因（batch r 诚实剩余）：r 批把 scripts/smoke_release_ui.py 更新为
零账号四屏（75951d8c），但 FRONTEND-CANON.md §2 护栏 5 / §3 发布清单
仍写旧「三屏 / 未来全景·经典·登录」口径，文档与脚本漂移。本测试把
现行口径钉住：§4 之前的现行节必须写四屏且点名四张截图、不得再出现
旧三屏口径；脚本必须真的产出同名四屏。§4 dist 变更账是带日期的
历史验证记录，其中的「三屏」是当时事实，不在本守卫范围内、不改。
"""

from __future__ import annotations

import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
CANON = ROOT / "FRONTEND-CANON.md"
SMOKE = ROOT / "scripts" / "smoke_release_ui.py"

SCREENS = ("01-model-gate", "02-future", "03-classic", "04-reopen")


def _current_canon() -> str:
    """§1–§3 现行口径（§4 历史变更账之前）。"""
    text = CANON.read_text(encoding="utf-8")
    head, sep, _ = text.partition("## 4.")
    assert sep, "FRONTEND-CANON.md 缺 §4 dist 变更账标题"
    return head


def test_canon_current_sections_say_zero_account_four_screens() -> None:
    current = _current_canon()
    assert "四屏" in current
    for screen in SCREENS:
        assert screen in current, f"现行口径未点名截图 {screen}"


def test_canon_current_sections_have_no_stale_three_screen_wording() -> None:
    current = _current_canon()
    # §3.3 末句以「旧口径已作废」形式提及三屏是允许的否定句；
    # 禁的是把三屏当现行要求写。逐行查：含「三屏」的行必须同时含作废/旧。
    for line in current.splitlines():
        if "三屏" in line:
            assert "作废" in line or "旧" in line, f"现行节仍有旧三屏口径: {line}"


def test_smoke_script_produces_the_same_four_screens() -> None:
    script = SMOKE.read_text(encoding="utf-8")
    for screen in SCREENS:
        assert f"{screen}.png" in script, f"冒烟脚本未产出 {screen}.png"
    # 零账号核心断言在脚本内（不是只改文档口径）
    assert "account_wall" in script
    assert "ACCOUNT_WALL_MARKERS" in script
