"""accept2: 设置·通用折叠子组 + 手机触控目标 ≥44px。

通用组原为十余张卡平铺过长，现拆 6 个折叠子组（桌面/手机共用
settingsHTML 同一结构），默认只展开外观，展开态存 setGroupOpen
跨 renderSettings 重渲染保留；原卡顺序/内容/控件不变。
手机触控补强全部 body.mobile 作用域，桌面尺寸不动。
390+1440 无头实测证据见 jarvis-2.0-programme/accept2-settings-*.png。
"""
from __future__ import annotations

import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]
INDEX = (ROOT / "ui2-workbench" / "index.html").read_text(encoding="utf-8") + (ROOT / "ui2-workbench" / "assets" / "host-settings.js").read_text(encoding="utf-8")  # host-modular 设置懒 chunk 同为宿主源


def test_general_settings_folded_into_six_groups():
    # 等强重定向（清理版入口）：设置现行分组 = 五组导航（通用/
    # 员工/权限/保险库/用量），默认停在通用组，组态 cur 跨
    # renderSettings 重渲染保留，设置只渲当前端并清另一端
    # （双渲致重复 id/密钥框双份，2026-12-18 第二批 D 组）；通用组内
    # 外观/通知/输入/性能等原卡行保留且顺序不变。
    assert 'var GROUPS=[["general","通用"],["bot","员工"],["perm","权限"],["vault","保险库"],["usage","用量"]];' in INDEX
    assert 'var cur="general";' in INDEX
    assert "window.setGroup=function(g){cur=g;if(window.jcClosePops)jcClosePops();" in INDEX
    assert 'var _o=_m?a:b;if(_o)_o.textContent="";' in INDEX
    assert "mountSettingsIsland" in INDEX
    settings = (ROOT / "frontend/src/workbench/settings-island.tsx").read_text(
        encoding="utf-8")
    markers = ['<div className="k">外观</div>', '<div className="k">通知与输入</div>',
               'summary="指点聊天"', 'summary="系统"']
    positions = [settings.index(m) for m in markers]
    assert positions == sorted(positions)


def test_general_group_content_and_order_preserved():
    # 原卡全部保留且顺序不变（只加折叠外壳，不丢内容）
    # 第四批语义合并真值：settings-island 骨架顺序，plugin/file 为
    # cards-island 槽位，p35/legacy/pair 为 settings 折叠组。
    settings = (ROOT / "frontend/src/workbench/settings-island.tsx").read_text(
        encoding="utf-8")
    markers = [
        '<div className="k">外观</div>',
        '<div className="k">通知与输入</div>',
        '<div data-jc-card="push" />',
        'summary="指点聊天"',
        'summary="系统"',
        '<div data-jc-card="plugin" />',
        '<div data-jc-card="file" />',
        '<P35Card group="a"',
        '<P35Card group="d"',
        '<LegacyFold',
        '<PairFold',
        'summary="数据与隐私"',
    ]
    positions = [settings.index(m) for m in markers]
    assert positions == sorted(positions)


def test_mobile_touch_targets_at_least_44px():
    # 全部 body.mobile 作用域：按钮/图标/输入/行高补到 ≥44，桌面不动
    # fe9: 44px 地板移入 guarantees 顶层（层序胜特异度，无 important）
    assert "@layer workbench,guarantees;" in INDEX
    assert "body.mobile button{min-height:var(--ctl);min-width:44px}" in INDEX  # --ctl=44px
    assert "body.mobile summary{min-height:var(--ctl)}" in INDEX
    assert 'body.mobile input:not([type="checkbox"])' in INDEX
    # 等强重定向（清理版入口）：旧 set-row/set-sw/cpick 不存在，现行
    # 设置行=set-line、下拉/输入=set-sel/set-in、开关=按钮（已被
    # body.mobile button 44 覆盖），逐项同口径锁 44。
    assert "body.mobile .set-line{min-height:var(--ctl)}" in INDEX
    assert "body.mobile .set-sel,body.mobile .set-in{min-height:var(--ctl)}" in INDEX
    assert "body.mobile .chip,body.mobile .suggest-chip{min-height:var(--ctl)}" in INDEX
    assert 'body.mobile input:not([type="checkbox"]),body.mobile select,body.mobile textarea{min-height:var(--ctl)}' in INDEX
    # 触控块内不得出现无 body.mobile 前缀的全局按钮/输入尺寸规则
    # ci27: accept2 section 头注释已退役，触控段以首末 body.mobile
    # 规则为界（summary..chip 五规则），段内仍须全 body.mobile 作用域
    block = INDEX.split("body.mobile summary{min-height:var(--ctl)}", 1)[1].split(
        "body.mobile .chip,body.mobile .suggest-chip{min-height:var(--ctl)}", 1)[0]
    for line in block.splitlines():
        line = line.strip()
        if "{" in line and not line.startswith(("/*", "*", "body.mobile")):
            raise AssertionError(f"touch rule not mobile-scoped: {line}")
    assert not re.search(r"(?<!body\.mobile )(?<!body\.mobile\.)button\{min-height:44px", block)
