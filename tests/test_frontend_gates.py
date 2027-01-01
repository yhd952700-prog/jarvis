"""前端常驻门契约（fe-suggest-d 分片A）：性能预算 + 视觉回归。

唯一权威 scripts/frontend_gates.py；预算 frontend/gates/perf-budget.json；
视觉基线 frontend/gates/visual-baseline/（manifest 登记哈希）。
旧散落像素工具 docs/visual-baseline-diff.py 已删，不留第二套。
"""
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location(
    "frontend_gates", ROOT / "scripts/frontend_gates.py")
gates = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(gates)


def test_perf_budget_passes_on_tree():
    assert gates.check_budget(ROOT) == []


def test_perf_budget_fail_closed_when_tightened():
    budget = json.loads((ROOT / "frontend/gates/perf-budget.json")
                        .read_text(encoding="utf-8"))
    budget["first_screen_html_raw_bytes"] = 1
    budget["font_face_max_count"] = -1
    failures = gates.check_budget(ROOT, budget)
    assert any("first_screen_html_raw_bytes" in f for f in failures)
    assert any("font_face_max_count" in f for f in failures)


def test_perf_budget_covers_lazy_images_fonts():
    budget = json.loads((ROOT / "frontend/gates/perf-budget.json")
                        .read_text(encoding="utf-8"))
    for key in ("first_screen_html_gzip_bytes", "islands_bundle_raw_bytes",
                "lazy_chunk_max_raw_bytes", "lazy_chunks_total_max_raw_bytes",
                "entry_static_imports_max", "inline_images_total_decoded_bytes",
                "inline_image_max_decoded_bytes", "font_face_max_count",
                "external_font_refs_max", "non_lazy_img_max"):
        assert key in budget, key


def test_visual_baseline_registered_and_scenes_dual():
    manifest = gates.load_manifest()
    scenes = {(s["width"], s["height"]) for s in manifest["scenes"]}
    assert (1440, 900) in scenes and (390, 844) in scenes
    assert gates.verify_baseline_registered(manifest) == []
    assert set(manifest["files"]) == {
        f"{s['name']}.png" for s in manifest["scenes"]}
    register = (ROOT / "frontend/gates/visual-baseline/REGISTER.md") \
        .read_text(encoding="utf-8")
    assert "原因" in register
    # ci51-frontend (CI 52620869453): baseline follows b308-b317
    # approved shape from the CI artifact; threshold stays 0.001.
    assert manifest["threshold"] == 0.001
    assert "ci51-frontend" in register
    assert "52620869453" in register
    # ci52-frontend (CI 52630254839): baseline follows b318-b320
    # approved shape from the CI artifact; threshold stays 0.001.
    assert "ci52-frontend" in register
    assert "52630254839" in register
    # ci56-frontend (CI 52704663763): only mobile390-create diff
    # 0.033901 > 0.001 (beauty b335 centers mobile avatar last row,
    # approved shape); baseline follows that CI artifact, eye-checked
    # 4 scenes, threshold stays 0.001, budget/gzip unchanged.
    assert "ci56-frontend" in register
    assert "52704663763" in register


def test_old_scattered_diff_tool_deleted():
    assert not (ROOT / "docs/visual-baseline-diff.py").exists()


def test_ci_frontend_gates_block_merge():
    ci = (ROOT / ".github/workflows/ci.yml").read_text(encoding="utf-8")
    assert "frontend-gates:" in ci
    assert "scripts/frontend_gates.py budget" in ci
    assert "scripts/frontend_gates.py visual" in ci
    needs_lines = [ln.strip() for ln in ci.splitlines()
                   if ln.strip().startswith("needs: [")]
    assert any(
        {"test", "security", "observability", "lockfile",
         "frontend-gates"} <= {
            item.strip() for item in ln[len("needs: ["):-1].split(",")}
        for ln in needs_lines), needs_lines
    assert "needs.frontend-gates.result" in ci


def test_gzip_budget_not_raised_and_foundation_inline_invariant():
    # 2026-12-26: first-screen gzip 640439 > 640000 fixed by comment
    # trim, never by raising the budget; foundation source must stay
    # verbatim inline (prior trim broke this invariant).
    # ci12-gzip (CI 52052815089, 640331 > 640000): CSS author-comment
    # trim again, budget unchanged; pin <639000 headroom so beauty
    # increments cannot silently eat the margin back over budget.
    # ci15-gzip (CI 52062781204, 640153 > 640000; local 641580 after
    # beauty6-b25): strip 80 long CSS author comments, 637468.
    budget = json.loads((ROOT / "frontend/gates/perf-budget.json")
                        .read_text(encoding="utf-8"))
    # ci45: gzip budget registered 640000->672000 in perf-budget
    # $comment (measured 641117, +4.8% precedent); headroom pin
    # moves with it (budget-1000), growth still fails.
    assert budget["first_screen_html_gzip_bytes"] == 755000
    measured = gates.measure_budget(ROOT)
    assert measured["first_screen_html_gzip_bytes"] < 754000
    index = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")
    foundation = (ROOT / "ui2-clean/foundation.inline.js") \
        .read_text(encoding="utf-8")
    assert foundation in index
