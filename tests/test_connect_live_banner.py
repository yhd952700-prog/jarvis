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
    # 前提：后缀文案确实只在启动横幅里出现（修复的正则须与之逐字一致）
    assert "尚未连接模型，去「连接模型」添加" in INDEX


def test_live_load_model_hub_refreshes_banner():
    m = re.search(
        r"async function liveLoadModelHub\(force\)\{.*?\n renderModels\(\);renderAll\(\)\}",
        INDEX, re.S)
    assert m, "liveLoadModelHub not found"
    body = m.group(0)
    assert "liveBannerText" in body
    assert "globalDefault" in body and "globalDefault.model" in body
    assert "尚未连接模型" in body  # 去后缀的正则与启动文案一致


def test_connect_live_verify_script_present_and_safe():
    script = (ROOT / "scripts" / "connect_live_verify.py").read_text(
        encoding="utf-8")
    # 禁用端口表与假上游/假 Key 口径在脚本内写死，防复跑误打真上游
    for port in ("9051", "9123", "8991", "8992", "8993", "9041", "9042"):
        assert port in script
    assert "127.0.0.1" in script
    assert "api.deepseek.com" not in script.split("FAKE_KEY")[1].split("\n")[0]
