"""r4 connect-live 真网关复测缺陷回归：保存连接后启动横幅陈旧。

缺陷：liveBoot 按 needsModelSetup 把「尚未连接模型，去「连接模型」添加」
写进 #liveBannerText 后永不刷新；用户在连接模型页保存连接并设为默认后，
横幅仍称未连接，与供应商卡/当前默认自相矛盾（真网关 Playwright 实测
save_banner_not_stale FAIL，刷新页面后才正确）。
修复：liveLoadModelHub 每次真加载后若已有全局默认模型，去掉横幅后缀。
真网关全流程证据见 scripts/connect_live_verify.py（可复跑）。
"""
from __future__ import annotations

import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]
INDEX = (ROOT / "ui2-workbench" / "index.html").read_text(encoding="utf-8")


def test_banner_suffix_written_at_boot():
    # 连接直达等强重定向（ci-ch）：横幅文案改为直达口径并带
    # "models" 直达动作（点横幅直达连接模型，不再指去菜单）。
    # 前提不变：文案只在启动横幅出现一次、且只在
    # needsModelSetup 分支写入（已连接时横幅清空）。
    suffix = "尚未连接模型，连接后员工才能回复和干活"
    assert INDEX.count(suffix) == 1
    assert ('if(info&&info.needsModelSetup)liveBanner("ok","' + suffix
            + '",false,"models");else liveBanner("", "",false);') in INDEX
    # 旧文案不得残留成第二处写入
    assert "尚未连接模型，去菜单「连接模型」添加" not in INDEX
    assert "尚未连接模型，去「连接模型」添加" not in INDEX


def test_live_load_model_hub_refreshes_banner():
    # 等强重定向（清理版入口）：旧 liveLoadModelHub 已退役，现行每次真
    # 加载模型中心 = mhSyncLive（保存/设默认/进连接模型页都经它）；
    # 加载后已有全局默认模型即清掉未连接横幅，横幅不得陈旧。
    body = INDEX.split("function mhSyncLive(){", 1)[1].split(
        "function mhDiscoverSaved", 1)[0]
    assert "loadModelHub(curSpaceId())" in body  # 单通道真读后端全局默认+备用，非本地猜测
    assert "liveBannerText" in body
    assert "d.globalDefault" in body and "gd.model" in body
    assert "尚未连接模型" in body  # 与启动横幅文案一致才清
    assert 'liveBanner("","",false)' in body  # 清横幅而非改写假状态


def test_connect_live_verify_script_present_and_safe():
    script = (ROOT / "scripts" / "connect_live_verify.py").read_text(
        encoding="utf-8")
    # 禁用端口表与假上游/假 Key 口径在脚本内写死，防复跑误打真上游
    for port in ("9051", "9123", "8991", "8992", "8993", "9041", "9042"):
        assert port in script
    assert "127.0.0.1" in script
    assert "api.deepseek.com" not in script.split("FAKE_KEY")[1].split("\n")[0]
