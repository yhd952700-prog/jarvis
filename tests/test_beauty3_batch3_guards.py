"""Beauty round 3 batch 3 guards (rows 85-126, 2026-12-25).

Drawers/panels/menus/folds: motion/micro-interaction, spacing,
dark+English residue, measured WCAG AA contrast, 44px touch.
Before shots (102, both ends, mock API): contrast fail 2 (select
check amber on tint 4.33), message hover actions 42px at rest
(entrance scale .96), overflow/pageerror 0. True defects fixed,
shape/function unchanged, plus product-upgrade P0/P1 UI items:
ActionPanel space fields single-source selector (no hand-typed
space IDs), quote 422 leads to external-profile form, toast queue
with assertive errors, task detail scroll/focus, perm sync settles.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INDEX = ROOT / "ui2-clean" / "index.html"
MIRROR = ROOT / "ui2-workbench" / "index.html"
EN = ROOT / "frontend" / "src" / "workbench" / "locales" / "en.json"
ORG = ROOT / "frontend" / "src" / "workbench" / "org-stage-island.tsx"
TASK = ROOT / "frontend" / "src" / "workbench" / "task-island.tsx"


def _html():
    return INDEX.read_text(encoding="utf-8")


def test_select_check_contrast_token():
    html = _html()
    assert ".jf-select-check{flex:none;color:var(--amber-strong)" in html
    assert ".jf-select-check{flex:none;color:var(--amber);" not in html


def test_msg_acts_rest_44_no_entrance_scale():
    html = _html()
    assert "scale(.96)" not in html.split(".msg-acts-bar")[1][:400]
    assert ".msg .msg-acts button{min-width:var(--ctl);" \
        "height:var(--ctl)" in html


def test_motion_literal_ls_actor_token():
    html = _html()
    assert "transition:transform .8s ease" not in html
    assert "transition:transform var(--dur-slow) var(--ease-out);" \
        "font:inherit;color:inherit}" in html


def test_space_menu_counts_en_parameterized():
    d = json.loads(EN.read_text(encoding="utf-8"))
    assert d["{{v1}} 位员工"] == "{{v1}} employees"
    assert d["{{v1}} 位成员"] == "{{v1}} members"
    assert "配置对外资料" in d and "保存对外资料" in d


def test_action_panel_space_single_source():
    src = ORG.read_text(encoding="utf-8")
    assert "isSpaceField" in src
    assert '"body.space_id"' in src and '"spaceId"' in src
    assert "companyOptions" in src and "_spaceFilter" in src
    assert "不填（全部可见范围）" in src
    # raw-result truncation is disclosed, not silent
    assert "原始结果已截断显示" in src


def test_quote_422_profile_form_not_dead_end():
    html = _html()
    assert 'key==="biz"&&e&&e.status===422' in html
    assert "box.needProfile=true" in html
    assert 'wkBtn("biz-profile-save","保存对外资料")' in html
    assert "updateExternalProfileI({body:{space_id:sp," in html
    assert 'wkBtn("biz-profile-toggle","配置对外资料")' in html


def test_toast_queue_error_assertive():
    html = _html()
    assert "__toastQ" in html and "__toastNext" in html
    assert 'bad?"alert":"status"' in html
    assert "bad?12000:2600" in html


def test_task_detail_scroll_focus():
    src = TASK.read_text(encoding="utf-8")
    assert "detailRef" in src
    assert 'scrollIntoView({ block: "start" })' in src
    assert "tabIndex={-1}" in src


def test_perm_sync_always_settles():
    html = _html()
    assert "e.toolPerm=e.permProfile;e.approval=e.permProfile;" in html
    assert "(state.employees||[]).forEach(function(e)" \
        "{permSyncEmployee(e)});" in html


def test_data_version_empty_dash_en_match():
    html = _html()
    assert 'slice(0,12)||"—")' in html


def test_mirror_in_sync():
    assert INDEX.read_bytes() == MIRROR.read_bytes()
