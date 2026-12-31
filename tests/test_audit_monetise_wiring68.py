"""Audit-monetise wiring68: template-render (jinja2) entry.

jinja2 (BSD-3-Clause, Copyright 2007 Pallets, LICENSE read) single
exit src.common.template_render was library-layer only (installed by
patrol takeover107, Hughes cannot click it). Priority useful batch
from the 155 countdown (given 3 / restricted 19 / pending 133):
paste a quotation-letter / message template with {{ name }}
placeholders plus options.context plain data, get the rendered text
through the sandboxed single exit (StrictUndefined, no loader,
globals cleared). Empty template, non-dict context, extra options,
undefined names and sandbox escapes fail closed 400; a missing
library is an honest 503 upstream.
"""
import random

import pytest
from fastapi import HTTPException

from src.gateway.text_tools_api import TextToolRunRequest, get_catalog, run_tool


def test_template_render_in_catalog():
    catalog = get_catalog()
    tools = {t["id"]: t for t in catalog["tools"]}
    assert "template-render" in tools
    tool = tools["template-render"]
    assert tool["library"] == "jinja2"
    assert tool["licence"] == "BSD-3-Clause"
    assert tool["api_connected"] is True
    assert tool["frontend_connected"] is True
    assert catalog["api_pending"] == 0
    assert catalog["total"] == catalog["api_connected"] >= 83
    assert tool["frontend_entry"]["example_text"]


def test_template_render_runs_blind_and_fails_closed():
    pytest.importorskip("jinja2")
    from src.common.template_render import render_template

    ok = run_tool("template-render", TextToolRunRequest(
        text="Dear {{ name }}, total {{ qty }} pcs at {{ price }} USD.",
        options={"context": {"name": "King", "qty": 500, "price": 7.19}}))
    assert ok["result"]["text"] == "Dear King, total 500 pcs at 7.19 USD."

    rng = random.Random(68)
    for _ in range(50):
        name = rng.choice(["King", "Hughes", "Buyer", ""])
        qty = rng.randint(0, 100000)
        price = rng.choice([7.19, 0.5, 100, 3.333])
        template = rng.choice([
            "Hi {{ name }} x{{ qty }}",
            "{{ name }}: {{ qty * 2 }}",
            "no placeholders",
            "Hi {{ missing }}",
            "{{ name.__class__ }}",
            "{% for i in range(3) %}{{ i }}{% endfor %}",
        ])
        context = {"name": name, "qty": qty, "price": price}
        expected = render_template(template, context)
        if expected is None:
            with pytest.raises(HTTPException) as excinfo:
                run_tool("template-render", TextToolRunRequest(
                    text=template, options={"context": context}))
            assert excinfo.value.status_code == 400
            continue
        got = run_tool("template-render", TextToolRunRequest(
            text=template, options={"context": context}))
        assert got["result"]["text"] == expected

    for bad_text, bad_options in [
        ("", {}),
        ("   ", {}),
        ("Hi {{ name }}", {}),
        ("Hi {{ name }}", {"context": "King"}),
        ("Hi {{ name }}", {"context": {"name": "King"}, "extra": 1}),
        ("{{ cycler }}", {"context": {}}),
        ("{% include '/etc/passwd' %}", {"context": {}}),
    ]:
        with pytest.raises(HTTPException) as excinfo:
            run_tool("template-render", TextToolRunRequest(
                text=bad_text, options=bad_options))
        assert excinfo.value.status_code == 400
