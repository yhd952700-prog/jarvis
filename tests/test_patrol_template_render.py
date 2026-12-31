"""Patrol takeover107: Jinja2 sandboxed template render single-exit guard."""
from src.common.template_render import render_template


def test_render_quotation_template():
    out = render_template(
        "Dear {{name}}, {{qty}} x {{item}} = {{qty * price}}",
        {"name": "Hughes", "qty": 3, "item": "jar", "price": 2},
    )
    assert out == "Dear Hughes, 3 x jar = 6"
    out2 = render_template(
        "{% for r in rows %}{{r.sku}}:{{r.qty}};{% endfor %}",
        {"rows": [{"sku": "A1", "qty": 2}, {"sku": "B2", "qty": 5}]},
    )
    assert out2 == "A1:2;B2:5;"


def test_sandbox_and_globals_blocked():
    for tpl in ["{{ ''.__class__.__mro__ }}", "{{ cycler }}",
                "{{ namespace(x=1) }}", "{{ range(3) }}",
                "{% include 'x' %}", "{{ config }}"]:
        assert render_template(tpl, {}) is None, tpl


def test_garbage_fail_closed():
    for tpl, ctx in [(None, {}), ("", {}), ("{{missing}}", {}),
                     ("{{x}}", None), ("{{x}}", {"x": object()}),
                     ("{{x}}", {"x": float("nan")}),
                     ("{{x}}", {"__x__": 1}),
                     ("x" * 100001, {}),
                     ("{{x}}", {"x": "y" * 100001})]:
        assert render_template(tpl, ctx) is None, (tpl, ctx)
