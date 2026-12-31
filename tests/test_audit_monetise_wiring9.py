"""Audit-monetise wiring9: phone-parse patrol library gets a daily entry.

phonenumberslite (Apache-2.0) single exit src.common.phone_number was
library-layer only with no text-tools catalog entry Hughes could reach.
"""
import pytest

from src.gateway.text_tools_api import TextToolRunRequest, get_catalog, run_tool


def test_phone_parse_in_catalog_connected():
    catalog = get_catalog()
    tools = {t["id"]: t for t in catalog["tools"]}
    assert "phone-parse" in tools
    tool = tools["phone-parse"]
    assert tool["library"] == "phonenumberslite"
    assert tool["licence"] == "Apache-2.0"
    assert tool["api_connected"] is True
    assert tool["frontend_connected"] is True
    assert catalog["api_pending"] == 0
    assert catalog["total"] == catalog["api_connected"] >= 35


def test_phone_parse_runs_and_fails_closed():
    pytest.importorskip("phonenumbers")
    ok = run_tool("phone-parse", TextToolRunRequest(text="+852 9871 8421"))
    assert ok["result"]["e164"] == "+85298718421"
    assert ok["result"]["region"] == "HK"
    from fastapi import HTTPException
    with pytest.raises(HTTPException) as exc:
        run_tool("phone-parse", TextToolRunRequest(text="+852 123"))
    assert exc.value.status_code == 400
