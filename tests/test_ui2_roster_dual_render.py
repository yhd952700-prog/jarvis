"""冒烟残留回归:live 手机 roster 显「还没有员工」但组织页数据在位。

根因:renderAll 只渲染当前模式的 roster,另一侧停留在 live 加载前的
空态;模式只在首载判定一次,跨断点 resize 不跟随。修复后双 roster
同源同渲,matchMedia change 跟随断点。本测试锁静态契约,真网关
390px 复验见 JOURNAL-fullaudit。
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
    # 双副标题同样无条件更新
    assert '$("#phSub").textContent' in body
    assert '$("#sideSub").innerHTML' in body


def test_mobile_breakpoint_change_follows_resize():
    src = INDEX.read_text(encoding="utf-8")
    assert 'matchMedia("(max-width:640px)")' in src
    assert 'addEventListener("change",e=>setMobile(e.matches))' in src
