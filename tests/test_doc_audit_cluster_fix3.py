"""Doc-audit cluster fix3: docs/UI terms gate must run in CI.

scripts/check_docs_ui_terms.py says it is CI-ready (doc <-> console
UI consistency: banned old page/button names, routes, ports), and
scripts/testshards/README.md registers it as "not in pytest, run
the script separately" -- but no workflow ran it at all, so the
gate never executed in CI (false green by non-run, Hughes
2026-12-30 backlog order). Running it on the integration head
also showed 7 banned-term hits that are all the product noun
"ui2 工作台" / "工作台同端口" / "运行工作台", not nav teaching;
the banned term targets teaching users to click a "工作台" nav
entry (renamed 自由对话), so the product-noun contexts are
allow-listed while nav teaching stays banned.
"""
import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _load(name):
    spec = importlib.util.spec_from_file_location(
        name, ROOT / "scripts" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def test_ui_terms_gate_runs_in_doc_lint_workflow():
    text = (ROOT / ".github" / "workflows" / "doc-lint.yml").read_text(
        encoding="utf-8")
    assert "python scripts/check_docs_ui_terms.py" in text, (
        "check_docs_ui_terms.py is not run by doc-lint.yml; the "
        "docs/UI consistency gate never executes in CI")
    # Trigger surface: the gate reads the script itself, the ui2
    # author source and frontend islands; editing any of those
    # must trigger doc-lint in both pull_request and push blocks.
    for pattern in ("'scripts/check_docs_ui_terms.py'",
                    "'ui2-clean/index.html'",
                    "'frontend/src/**'"):
        assert text.count(pattern) >= 2, (
            f"{pattern} missing from doc-lint.yml paths (found "
            f"{text.count(pattern)}); editing it would not "
            "trigger the UI-terms gate")


def test_workbench_product_noun_allowed_nav_teaching_banned():
    gate = _load("check_docs_ui_terms")
    meta = gate.BANNED_TERMS["工作台"]
    allowed = meta.get("allow_line_contains", [])

    def line_banned(line):
        return "工作台" in line and not any(t in line for t in allowed)

    # Product-noun contexts used by README/mobile-access pass.
    assert not line_banned("网关根路径同源服务 ui2 工作台")
    assert not line_banned("手动启动（只起网关，工作台同端口）")
    assert not line_banned("运行工作台不需要 Node.js")
    # Nav teaching stays banned.
    assert line_banned("点击左侧「工作台」进入")
    assert line_banned("点工作台按钮")
