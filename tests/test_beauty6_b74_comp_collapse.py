"""beauty6-b74: no employees -> right computer zone collapses.

Hughes nodded 2026-12-27 06:37 PST ("好的"): whole right zone
collapses, centre centred; after creating an employee it expands
with computer screen filling and 成果/日志 tabs. One-line intro.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HOST = ROOT / "ui2-clean/index.html"


def test_no_emp_right_zone_collapsed_centre():
    host = HOST.read_text(encoding="utf-8")
    assert "beauty6-b74" in host
    css = host.split("beauty6-b74", 1)[1].split("</style>", 1)[0]
    assert "body.no-emp .comp{display:none}" in css
    assert "body.no-emp #view-chat.on{grid-template-columns:minmax(0,1fr)}" in css
    assert ".empty-create" in css and "margin-inline:auto" in css


def test_with_emp_comp_fills():
    host = HOST.read_text(encoding="utf-8")
    css = host.split("beauty6-b74", 1)[1].split("</style>", 1)[0]
    assert ".comp{display:flex;flex-direction:column" in css
    assert ".comp .screen{flex:1" in css
