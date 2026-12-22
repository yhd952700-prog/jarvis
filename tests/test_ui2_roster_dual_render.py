"""双渲收敛回归:桌面/手机只渲当前端,另一端清空,切端重渲。

历史:1be8a826 曾以「双 roster 同源同渲」修手机空态;后 d054a05f
有意改单渲——双份同驻致重复 id,手机表单 getElementById 误命中
桌面隐藏份。本线(2026-12-17)判定单渲方向正确、旧断言过期,但
单渲实现不清另一端:切端后旧份仍同驻(重复 id 复发),模型页更
仍双渲两份表单(隐藏份留已填 Key)。现行定版:roster/模型/apps/
skills/tools 均只渲当前端并清另一端;原手机空态根因由切端同步
保证——setMobile 路由同步后 renderAll 重渲当前端名单,matchMedia
change 跟随断点。断言按此重锁,不降强度:旧「双渲」断言换成
「单渲+清另一端+切端重渲」三件套。
o 批注记保留:副标题现行形态(sideSub 已删、计数行删除)。
"""
from pathlib import Path

INDEX = Path(__file__).resolve().parents[1] / "ui2-workbench" / "index.html"


def _body(src: str, start_marker: str, end_marker: str) -> str:
    start = src.index(start_marker)
    end = src.index(end_marker, start)
    return src[start:end]


def _render_all_body() -> str:
    return _body(INDEX.read_text(encoding="utf-8"),
                 "function renderAll(){", "\nfunction phShow(")


def test_render_all_renders_only_active_roster_and_clears_other():
    body = _render_all_body()
    # 只渲当前端:同一 _rh 写当前端名单,不得双写
    assert 'renderRosterIsland(_m?"phList":"roster")' in body
    # 另一端清空,切端后不留旧份同驻(重复 id)
    assert '_o=$(_m?"#roster":"#phList")' in body
    assert 'if(_o&&_o.firstChild)_o.replaceChildren()' in body
    # 名单渲染在模式分支之前,两端共用同一 rosterHTML 同源
    assert "rosterHTML" not in body
    assert body.index("renderRosterIsland") < body.index("_sec(renderPhone)")
    # 副标题现行形态:计数行删除,列表本身可见;sideSub 不得回退
    assert "phSub" not in body
    assert "roster-count" not in INDEX.read_text(encoding="utf-8")
    assert "sideSub" not in body


def test_switch_side_rerenders_roster_and_clears_models_form():
    src = INDEX.read_text(encoding="utf-8")
    body = _body(src, "function setMobile(m){", "\nfunction closeModal(")
    # 切端路由同步后 renderAll 重渲当前端名单(原手机空态根因防复发)
    assert "renderAll()" in body
    # 切端清非当前端模型表单(已填 Key 不跨端同驻)并失效其缓存
    assert '_mw=$(m?"#models":"#phModels")' in body
    assert "if(_mw&&_mw.firstChild)_mw.replaceChildren()" in body
    assert "renderModels()" in body  # 切端后当前端重渲（_mhCache 已退役）


def test_models_render_only_active_side():
    src = INDEX.read_text(encoding="utf-8")
    body = _body(src, "function renderModels(){", "\nfunction testProvider(")
    assert 'el=$(mobile?"#phModels":"#models")' in body
    assert 'other=$(mobile?"#models":"#phModels")' in body
    assert 'other.replaceChildren()' in body
    # 模型表单 island 化：只挂当前端容器，另一端清空不留 Key 表单
    assert "mountConnectIsland(el,mhSnapshot(),mhBridge())" in body
    # 不得再双份循环渲染
    assert '[[d,"d"],[m,"ph"]]' not in body


def test_apps_skills_tools_clear_inactive_side():
    # 等强重定向（清理版入口）：技能与工具合并为一个 skillsWrap
    # （tabs 切技能/工具/MCP），清 skillsWrap 即清工具份；apps 与
    # skills 两对容器均只渲当前端并清另一端，旧双写 forEach 不得回退。
    src = INDEX.read_text(encoding="utf-8")
    # 第三批片B island 化等强重定向：apps/skills 宿主 render 仍只渲
    # 当前端并清另一端（replaceChildren），island 挂当前端容器。
    assert 'var _o=document.querySelector(_m?"#appsWrap":"#phAppsWrap");if(_o)_o.replaceChildren()' in src
    assert 'var _t=_m?"phAppsWrap":"appsWrap"' in src
    assert "mountAppsIsland(_t,snapshot(),bridge)" in src
    assert 'var _ids=_tools?["toolsWrap","phToolsWrap"]:["skillsWrap","phSkillsWrap"]' in src
    assert 'var _o=document.getElementById(_m?_ids[0]:_ids[1]);if(_o)_o.replaceChildren()' in src
    assert "mountSkillsIsland(_m?_ids[1]:_ids[0],snapshot(),bridge)" in src
    assert '["appsWrap","phAppsWrap"].forEach' not in src
    assert '["skillsWrap","phSkillsWrap"].forEach' not in src


def test_mobile_breakpoint_change_follows_resize():
    # 等强重定向（清理版入口）：断点监听现行形态——初值即
    # setMobile(matches)，change 跟随 resize，旧浏览器 addListener
    # 兜底，三件套齐全。
    src = INDEX.read_text(encoding="utf-8")
    assert 'var __jcMq=matchMedia("(max-width:640px)");try{setMobile(__jcMq.matches)}' in src
    assert 'JarvisClean.on(__jcMq,"change",function(e){setMobile(e.matches)})' in src
    assert "__jcMq.addListener(function(e){setMobile(e.matches)})" in src
