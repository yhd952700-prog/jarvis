"""Audit-monetise wiring93: markdown-check entry."""
import random

import pytest
from fastapi import HTTPException

from src.gateway.text_tools_api import (
    TextToolRunRequest, get_catalog, run_tool)

MD = (
    "# SecretTitle\n\nIntro [link](https://secret.example.com) text.\n\n"
    "## Section One\n\n- item one\n- item two\n\n"
    "```python\nprint('secret')\n```\n\n"
    "![alt](secret.png)\n\n> quoted secret\n"
)


def test_entry_in_catalog():
    catalog = get_catalog()
    tools = {t["id"]: t for t in catalog["tools"]}
    assert "markdown-check" in tools
    assert tools["markdown-check"]["library"] == "markdown-it-py"
    assert tools["markdown-check"]["api_connected"] is True
    assert tools["markdown-check"]["frontend_connected"] is True
    assert tools["markdown-check"]["frontend_entry"]["example_text"]
    assert "rst-check" in tools
    assert "pod-check" in tools
    assert catalog["api_pending"] == 0
    assert catalog["total"] == catalog["api_connected"] >= 195


def test_runs_blind_and_fails_closed():
    ok = run_tool("markdown-check", TextToolRunRequest(
        text=MD, options={}))["result"]
    assert ok == {"title_count": 1, "section_count": 1,
                  "subsection_count": 0, "list_item_count": 2,
                  "table_count": 0, "code_block_count": 1,
                  "link_count": 1, "image_count": 1,
                  "blockquote_count": 1}
    for secret in ("SecretTitle", "secret"):
        assert secret not in str(ok)

    rng = random.Random(93)
    for _ in range(50):
        items = rng.randrange(0, 5)
        links = rng.randrange(0, 4)
        images = rng.randrange(0, 3)
        body = "# DocTitle\n\n"
        body += " ".join(
            f"[l{i}](https://example.com/{i})" for i in range(links))
        body += "\n\n" + "".join(f"- item {i}\n" for i in range(items))
        body += "".join(f"\n![a](img{i}.png)\n" for i in range(images))
        result = run_tool("markdown-check", TextToolRunRequest(
            text=body, options={}))["result"]
        assert result["title_count"] == 1
        assert result["list_item_count"] == items
        assert result["link_count"] == links
        assert result["image_count"] == images

    for bad_text, bad_options in [
            ("", {}), ("just prose no structure", {}),
            (MD, {"x": 1})]:
        with pytest.raises(HTTPException) as exc:
            run_tool("markdown-check", TextToolRunRequest(
                text=bad_text, options=bad_options))
        assert exc.value.status_code == 400
