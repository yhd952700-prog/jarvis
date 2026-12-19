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
INDEX = (ROOT / "ui2-workbench" / "index.html").read_text(encoding="utf-8")


def test_general_settings_folded_into_six_groups():
    # 等强重定向（清理版入口）：设置现行分组 = 五组导航（通用/
    # Bot/权限/保险库/用量），默认停在通用组，组态 cur 跨
    # renderSettings 重渲染保留，设置只渲当前端并清另一端
    # （双渲致重复 id/密钥框双份，2026-12-18 第二批 D 组）；通用组内
    # 外观/通知/输入/性能等原卡行保留且顺序不变。
    assert 'var GROUPS=[["general","通用"],["bot","Bot"],["perm","权限"],["vault","保险库"],["usage","用量"]];' in INDEX
    assert 'var cur="general";' in INDEX
    assert "window.setGroup=function(g){cur=g;window.renderSettings()};" in INDEX
    assert 'var _o=_m?a:b;if(_o)_o.innerHTML="";var _t=_m?b:a;if(_t)_t.innerHTML=html(_m?"phShow":"show");' in INDEX
    markers = ['line("外观","浅色"', 'line("通知",', 'line("输入",', 'line("性能",']
    positions = [INDEX.index(m) for m in markers]
    assert positions == sorted(positions)


def test_general_group_content_and_order_preserved():
    # 原卡全部保留且顺序不变（只加折叠外壳，不丢内容）
    markers = [
        '<div class="k">外观</div>',
        '<div class="k">输入</div>',
        '<div class="k">指点聊天</div>',
        '<div class="k">系统</div>',
        '<div class="k">更新</div>',
        '<div class="k">性能</div>',
        '<div class="k">通知</div>',
        "${p35CardHTML()}",
        "${p35fCardHTML()}",
        "${pluginStatusCardHTML()}",
        "${pairCardHTML()}",
        '<div class="k">数据与隐私</div>',
    ]
    positions = [INDEX.index(m) for m in markers]
    assert positions == sorted(positions)


def test_mobile_touch_targets_at_least_44px():
    # 全部 body.mobile 作用域：按钮/图标/输入/行高补到 ≥44，桌面不动
    assert "body.mobile button{min-height:44px!important;min-width:44px!important}" in INDEX
    assert "body.mobile summary{min-height:44px}" in INDEX
    assert 'body.mobile input:not([type="checkbox"])' in INDEX
    # 等强重定向（清理版入口）：旧 set-row/set-sw/cpick 不存在，现行
    # 设置行=set-line、下拉/输入=set-sel/set-in、开关=按钮（已被
    # body.mobile button 44 覆盖），逐项同口径锁 44。
    assert "body.mobile .set-line{min-height:44px}" in INDEX
    assert "body.mobile .set-sel,body.mobile .set-in{min-height:44px}" in INDEX
    assert "body.mobile .chip,body.mobile .suggest-chip{min-height:44px}" in INDEX
    assert 'body.mobile select,body.mobile textarea{min-height:44px}' in INDEX
    # 触控块内不得出现无 body.mobile 前缀的全局按钮/输入尺寸规则
    # F-03: 18 style 块并回主样式，触控段以 section 头为界
    block = INDEX.split("accept2 手机触控目标", 1)[1].split("/* =====", 1)[0].split("</style>", 1)[0]
    for line in block.splitlines():
        line = line.strip()
        if "{" in line and not line.startswith(("/*", "*", "body.mobile")):
            raise AssertionError(f"touch rule not mobile-scoped: {line}")
    assert not re.search(r"(?<!body\.mobile )(?<!body\.mobile\.)button\{min-height:44px", block)
