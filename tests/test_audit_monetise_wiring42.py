"""Audit-monetise wiring42: chinese-script entry.

opencc-python-reimplemented (Apache-2.0) single exit
src.common.chinese_script was library-layer only (patrol takeover93);
Hughes cannot click it. Priority useful batch from the 155 countdown
(given 3 / restricted 19 / pending 133): paste Simplified Chinese to
get Traditional (options direction=t2s reverses, s2twp localises
Taiwan vocabulary, s2hk Hong Kong variant). Empty/bad direction
fail closed 400.
"""
import random

import pytest

from src.gateway.text_tools_api import TextToolRunRequest, get_catalog, run_tool


def test_chinese_script_in_catalog():
    catalog = get_catalog()
    tools = {t["id"]: t for t in catalog["tools"]}
    assert "chinese-script" in tools
    tool = tools["chinese-script"]
    assert tool["library"] == "opencc-python-reimplemented"
    assert tool["licence"] == "Apache-2.0"
    assert tool["api_connected"] is True
    assert tool["frontend_connected"] is True
    assert catalog["api_pending"] == 0
    assert catalog["total"] == catalog["api_connected"] >= 59
    assert tool["frontend_entry"]["example_text"]


def test_chinese_script_runs_blind_and_fails_closed():
    pytest.importorskip("opencc")
    from src.common.chinese_script import convert_chinese_script

    ok = run_tool("chinese-script", TextToolRunRequest(
        text="简体中文软件", options={}))
    assert ok["result"]["converted"] == convert_chinese_script(
        "简体中文软件", "s2t")
    assert ok["result"]["direction"] == "s2t"

    tw = run_tool("chinese-script", TextToolRunRequest(
        text="软件", options={"direction": "s2twp"}))
    assert tw["result"]["converted"] == "軟體"

    back = run_tool("chinese-script", TextToolRunRequest(
        text=ok["result"]["converted"], options={"direction": "t2s"}))
    assert back["result"]["converted"] == convert_chinese_script(
        ok["result"]["converted"], "t2s")

    rng = random.Random(42)
    chars = "简体中文软件开发测试数据网络学习工作生活时间"
    for _ in range(50):
        text = "".join(rng.choice(chars) for _ in range(rng.randint(1, 12)))
        got = run_tool("chinese-script", TextToolRunRequest(
            text=text, options={}))
        assert got["result"]["converted"] == convert_chinese_script(
            text, "s2t")

    from fastapi import HTTPException
    bad = [("", {}), ("   ", {}),
           ("简体", {"direction": "sideways"}),
           ("简体", {"direction": ""}),
           ("简体", {"direction": 123}),
           ("", {"direction": "t2s"})]
    for text, options in bad:
        with pytest.raises(HTTPException) as exc:
            run_tool("chinese-script",
                     TextToolRunRequest(text=text, options=options))
        assert exc.value.status_code == 400
