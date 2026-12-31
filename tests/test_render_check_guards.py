"""render-check guards 20261227: residual render shapes fail closed."""
from src.ai.skill_prompt import render_skill_prompt
from src.workflow.engine import _render

REC = [{"id": "s1", "name": "技能", "enabled": True, "content": "正文"}]
BIND = [{"employee": "员工", "skill_id": "s1", "created_at": "2026"}]


def test_workflow_template_garbage_no_crash_no_secret():
    assert _render({"x": 1}, {"a": "b"}) == ""
    assert _render(123, {}) == ""
    assert _render("{{a}}", {"a": {"token": "SECRET123"}}) == ""
    assert _render("{{a}}", {"a": [{"token": "SECRET123"}]}) == ""
    assert _render("{{a}}", {"a": float("nan")}) == ""
    assert _render("{{a}}", {"a": float("inf")}) == ""
    assert _render("{{a}}", [1]) == ""
    assert _render("hi {{a}} {{b}}", {"a": "x", "b": 3}) == "hi x 3"
    assert len(_render("{{a}}", {"a": "x" * 100000})) <= 20000


def test_skill_prompt_budget_judged():
    for bad in ("8000", float("nan"), float("inf"), True, None, {"x": 1}):
        out = render_skill_prompt("员工", records=REC, bindings=BIND, budget=bad)
        assert out.chars <= 8000
    big = [dict(REC[0], content="x" * 50000)]
    out = render_skill_prompt("员工", records=big, bindings=BIND, budget=10**9)
    assert out.chars <= 8000 + 2100  # skill budget cap + run block budget


def test_skill_prompt_rows_judged():
    assert render_skill_prompt("员工", records="abc", bindings=BIND).included == []
    assert render_skill_prompt("员工", records=["x"], bindings=BIND).included == []
    assert render_skill_prompt("员工", records=REC, bindings="abc").included == []
    assert render_skill_prompt("员工", records=REC, bindings=["x"]).included == []
    bad_meta = [dict(REC[0], metadata="x")]
    assert render_skill_prompt("员工", records=bad_meta, bindings=BIND).included == ["技能"]


def test_skill_prompt_enabled_and_names_judged():
    off = [dict(REC[0], enabled="false")]
    assert render_skill_prompt("员工", records=off, bindings=BIND).included == []
    secret_name = [dict(REC[0], name={"token": "SECRET123"})]
    out = render_skill_prompt("员工", records=secret_name, bindings=BIND)
    assert "SECRET123" not in out.text
    assert render_skill_prompt(
        "员工", records=REC, bindings=BIND, disabled_skills="技能").included == ["技能"]
    assert render_skill_prompt(
        {"token": "SECRET123"}, records=REC, bindings=BIND).included == []


def test_desktop_render_payload_judged():
    from src.desktop.app import DesktopApp

    app = DesktopApp.__new__(DesktopApp)
    app._boot_pending = True
    app._closing = False
    seen = {}

    class _Label:
        def config(self, text=None):
            seen["text"] = text

    app._labels = {"startup": _Label()}
    app._render_startup_progress("garbage")
    assert "SECRET" not in seen.get("text", "")
    app._render_startup_progress(
        {"last_stage": {"token": "SECRET123"}, "elapsed": {"x": 1},
         "reachable": "false"})
    assert "SECRET123" not in seen["text"]
    # payload garbage must not crash / fake running
    app._labels = {}
    app._tray = None
    app._render_status("garbage")
    assert app._last_health_ok is False
    app._render_status({"running": "false", "health": {"ok": True}})
    assert app._last_health_ok is False
