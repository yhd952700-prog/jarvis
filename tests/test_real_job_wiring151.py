"""Real-job wiring151: qr-generate entry via segno single exit.

segno (BSD-3-Clause, locked 1.6.6) is declared in pyproject base
dependencies and locked, but only the TOTP setup path used it; no
daily entry Hughes could reach to make a QR code (e.g. WhatsApp
link for a buyer). Paste text/URL plus optional options.error
(l/m/q/h), get version/designator/module count and inline SVG from
the single exit src.common.qr_generate. Empty/overlong text, bad
error level or extra options fail closed 400; missing library is
honest 503 upstream.
"""
import random
import string

import pytest
from fastapi import HTTPException

from src.gateway.text_tools_api import (
    TextToolRunRequest, get_catalog, run_tool)


def test_qr_generate_in_catalog():
    catalog = get_catalog()
    tools = {t["id"]: t for t in catalog["tools"]}
    assert "qr-generate" in tools
    tool = tools["qr-generate"]
    assert tool["library"] == "segno"
    assert tool["api_connected"] is True
    assert tool["frontend_connected"] is True
    assert catalog["api_pending"] == 0
    assert catalog["total"] == catalog["api_connected"] >= 122
    assert tool["frontend_entry"]["example_text"]


def test_qr_generate_runs_blind_and_fails_closed():
    segno = pytest.importorskip("segno")

    ok = run_tool("qr-generate", TextToolRunRequest(
        text="https://wa.me/85298718421", options={}))["result"]
    ref = segno.make("https://wa.me/85298718421", error="m", micro=False)
    assert ok["version"] == ref.version
    assert ok["designator"] == ref.designator
    assert ok["error"] == "M"
    assert ok["modules"] == ref.version * 4 + 17
    assert ok["svg"].startswith("<svg")
    assert ok["svg"] == ref.svg_inline(scale=4)

    rng = random.Random(151)
    alphabet = string.ascii_letters + string.digits + "-._~:/?#@!$&'()*+,;=%"
    for _ in range(50):
        text = "".join(rng.choice(alphabet)
                       for _ in range(rng.randint(1, 120)))
        level = rng.choice("lmqh")
        got = run_tool("qr-generate", TextToolRunRequest(
            text=text, options={"error": level}))["result"]
        ref = segno.make(text, error=level, micro=False)
        assert got["version"] == ref.version
        assert got["designator"] == ref.designator
        assert got["error"] == ref.error  # segno may boost level
        assert got["modules"] == ref.version * 4 + 17
        assert got["svg"] == ref.svg_inline(scale=4)

    for bad_text, bad_options in [
            ("", {}), ("   ", {}), ("x" * 2001, {}),
            ("hello", {"error": "z"}), ("hello", {"error": 1}),
            ("hello", {"error": "m", "x": 1})]:
        with pytest.raises(HTTPException) as exc:
            run_tool("qr-generate", TextToolRunRequest(
                text=bad_text, options=bad_options))
        assert exc.value.status_code == 400
