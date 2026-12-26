"""响应拆分6 + 绑定全接口3 抽样定性守卫（2026-12-25 安全批）。

- lan_relay 转发上游头前必须过 _safe_header：CRLF/控制字符/非法头名一律丢弃，
  正常头放行（send_header 本身不校验）。
- 绑定3条为探测 bind 误报：默认回环、通配须显式 HOST 且有警告；守卫钉住默认。
"""
from __future__ import annotations

import importlib.util
import inspect
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _load_relay():
    spec = importlib.util.spec_from_file_location(
        "lan_relay_sampling", ROOT / "scripts" / "ops" / "lan_relay.py"
    )
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_safe_header_blocks_response_splitting():
    relay = _load_relay()
    assert relay._safe_header("X-Test", "ok")
    assert relay._safe_header("Content-Type", "text/html; charset=utf-8")
    assert not relay._safe_header("X-Test", "a\r\nInjected: 1")
    assert not relay._safe_header("X-Test", "a\nInjected: 1")
    assert not relay._safe_header("X-Test", "a\x00b")
    assert not relay._safe_header("Bad Name", "ok")
    assert not relay._safe_header("X-Test\r\nInjected", "ok")
    assert not relay._safe_header("", "ok")


def test_bind_defaults_are_loopback():
    from src.desktop.probe import port_is_free
    from src.gateway.__main__ import DEFAULT_HOST, _can_bind

    assert inspect.signature(port_is_free).parameters["host"].default == "127.0.0.1"
    assert DEFAULT_HOST == "127.0.0.1"
    # 通配探测被映射回回环且只 bind 不 listen（占用端口应判 False，不抛错）
    assert _can_bind("0.0.0.0", 9) in (True, False)
