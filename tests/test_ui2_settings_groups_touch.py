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
    for key, title in (
        ("appearance", "外观"),
        ("input", "输入与语音"),
        ("system", "系统、更新与性能"),
        ("notify", "通知"),
        ("advanced", "高级状态与工具"),
        ("device", "设备与数据"),
    ):
        assert f'grp("{key}","{title}"' in INDEX
    assert 'class="set-group" data-set-group="${k}"' in INDEX
    # 默认只展开外观
    assert "let setGroupOpen={appearance:true}" in INDEX
    # 展开态跨重渲染保留（点「查看」触发 renderSettings 不折回）
    assert 'ontoggle="setGroupToggle(\'${k}\',this.open)"' in INDEX
    assert "function setGroupToggle(k,open){setGroupOpen[k]=!!open}" in INDEX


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
    assert "body.mobile .set-row{min-height:44px}" in INDEX
    assert "body.mobile .set-sw{min-width:44px;min-height:44px" in INDEX
    # cpick 隐藏原生 select 不被撑高，可见目标 cpick-btn 本身 44
    assert "body.mobile .cpick>select{min-height:0}" in INDEX
    # 开关 checkbox 包 label 作 44px 目标，视觉尺寸不变
    assert '<label class="set-sw"><input type="checkbox"' in INDEX
    # 触控块内不得出现无 body.mobile 前缀的全局按钮/输入尺寸规则
    block = INDEX.split("accept2 手机触控目标", 1)[1].split("</style>", 1)[0]
    for line in block.splitlines():
        line = line.strip()
        if "{" in line and not line.startswith(("/*", "*", "body.mobile")):
            raise AssertionError(f"touch rule not mobile-scoped: {line}")
    assert not re.search(r"(?<!body\.mobile )(?<!body\.mobile\.)button\{min-height:44px", block)
