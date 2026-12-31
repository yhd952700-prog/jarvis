"""Mature form components (fe-suggest-a 片3, 2026-12-19).

Sole authority: frontend/src/workbench/form-island.tsx on Radix UI
Select/Switch/Tabs/Popover + cmdk search (all MIT, direct deps).
Native <select> and hand-rolled switch/tablist are deleted from the
islands; trigger class/id/aria-label morphology and the existing
bridge single channel are preserved (host ownFromPick reads
data-jf-value for the uncontrolled ownership pickers).
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WB = ROOT / "frontend" / "src" / "workbench"
INDEX = (ROOT / "ui2-clean" / "index.html").read_text(encoding="utf-8")
FORM = (WB / "form-island.tsx").read_text(encoding="utf-8")
PKG = json.loads((ROOT / "frontend" / "package.json").read_text())


def test_form_island_sole_authority_on_mature_core():
    for name in ("FormSelect", "FormSwitch", "FormSegmented",
                 "FormDateTime", "FormField", "parseFormOptions"):
        assert f"export function {name}" in FORM, name
    for dep in ("@radix-ui/react-select", "@radix-ui/react-switch",
                "@radix-ui/react-tabs", "@radix-ui/react-popover", "cmdk"):
        assert dep in PKG["dependencies"], dep
        assert dep in FORM, dep
    assert "MIT" in FORM
    # searchable long lists go through cmdk, plain ones Radix Select
    assert "Command.Input" in FORM and "Select.Root" in FORM
    # empty-string business value survives the Radix no-empty-item rule
    assert "__jf_empty__" in FORM
    # validation surface semantics
    assert 'role="alert"' in FORM
    # no second backend channel in the component layer
    assert "fetch(" not in FORM


def test_no_native_select_or_handrolled_switch_tablist_left():
    total = 0
    for f in WB.glob("*.tsx"):
        if f.name == "form-island.tsx":
            continue
        src = f.read_text(encoding="utf-8")
        # ci-i: org-flow chunk keeps one native select (node-type
        # picker in the lazy graph editor); every other island zero.
        if f.name == "org-flow-chunk.tsx":
            assert src.count("<select") == 1, f.name
        else:
            assert "<select" not in src, f.name
            assert "</select>" not in src, f.name
        total += src.count("<FormSelect")
    assert total == 73, total  # ci20: +1 boot-sound select (settings)  # ci16: +8 FormSelect (backend-all settings)  # ci-repair-beauty-fe measured 64 (统一 DispatchForm 收进 form-island, 入口重复 FormSelect 消除; native <select> still zero outside org-flow)
    skills = (WB / "skills-island.tsx").read_text(encoding="utf-8")
    assert "<FormSwitch" in skills and 'role="switch"' not in skills
    settings = (WB / "settings-island.tsx").read_text(encoding="utf-8")
    assert "<FormSwitch" in settings
    computer = (WB / "computer-island.tsx").read_text(encoding="utf-8")
    assert "<FormSegmented" in computer and 'role="tablist"' not in computer
    create = (WB / "create-island.tsx").read_text(encoding="utf-8")
    assert "<FormField" in create


def test_morphology_and_host_channel_preserved():
    # trigger keeps caller classes; jf CSS lives in the single ui2 sheet
    assert '" jf-select"' in FORM and "data-jf-value" in FORM
    for cls in (".jf-select{", ".jf-select-content{", ".jf-select-item{",
                ".jf-search-input{", ".jf-field-err{"):
        assert cls in INDEX, cls
    # host ownership pickers: same single read channel, new value source
    assert 'getAttribute("data-jf-value")' in INDEX
    assert "function ownFromPick" in INDEX
    # author-code MutationObserver discipline kept (bundle excluded)
    author = INDEX.split("/*__JARVIS_ISLANDS_START__*/")[0] + \
        INDEX.split("/*__JARVIS_ISLANDS_END__*/")[-1]
    assert "MutationObserver" not in author
    # dual entry byte-identical after sync
    twin = (ROOT / "ui2-workbench" / "index.html").read_bytes()
    assert twin == (ROOT / "ui2-clean" / "index.html").read_bytes()
