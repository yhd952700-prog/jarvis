"""冒烟残留回归:live 手机 roster 显「还没有员工」但组织页数据在位。

根因:renderAll 只渲染当前模式的 roster,另一侧停留在 live 加载前的
空态;模式只在首载判定一次,跨断点 resize 不跟随。修复后双 roster
同源同渲,matchMedia change 跟随断点。本测试锁静态契约,真网关
390px 复验见 JOURNAL-fullaudit。
o 批重锁:副标题按 c017f3a2 现行形态（sideSub 已删、phSub 守卫式
渲染）,双 roster 同源同渲断言不变。
"""
from pathlib import Path

INDEX = Path(__file__).resolve().parents[1] / "ui2-workbench" / "index.html"


def _render_all_body() -> str:
    src = INDEX.read_text(encoding="utf-8")
    start = src.index("function renderAll(){")
    end = src.index("\nfunction phShow(", start)
    return src[start:end]


def test_render_all_renders_both_rosters_from_same_state():
    body = _render_all_body()
    # 双名单在模式分支之前同源渲染,不再各归一个分支
    assert '$("#phList").innerHTML=_rh' in body
    assert '$("#roster").innerHTML=_rh' in body
    assert body.index('$("#phList")') < body.index('classList.contains("mobile")')
    assert body.index('$("#roster")') < body.index('classList.contains("mobile")')
    # 副标题现行形态（c017f3a2 左栏简化：sideSub 元素与渲染一并
    # 删除、phSub 元素删除后渲染改守卫式，元素不在不报错）；
    # 双名单同源同渲口径不变，sideSub 不得回退
    assert "phSub" not in body  # Hughes 2026-12-17:计数行删除,列表本身可见
    assert "roster-count" not in INDEX.read_text(encoding="utf-8")
    assert "sideSub" not in body


def test_mobile_breakpoint_change_follows_resize():
    src = INDEX.read_text(encoding="utf-8")
    assert 'matchMedia("(max-width:640px)")' in src
    assert 'addEventListener("change",e=>setMobile(e.matches))' in src
