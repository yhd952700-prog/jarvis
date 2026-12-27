from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
A=(ROOT/'ui2-clean/index.html').read_text(encoding='utf-8')
B=(ROOT/'ui2-workbench/index.html').read_text(encoding='utf-8')
def block(s): return s.split('/*beauty6-b83*/')[1].split('</style>')[0]
def test_b83_block_both_copies_identical():
    assert '/*beauty6-b83*/' in A and '/*beauty6-b83*/' in B
    assert block(A)==block(B)
def test_settings_no_orphan_no_usage_row():
    b=block(A)
    assert '#ph-settings .ph-h{display:none}' in b
    assert '.set-nav>button{flex:1 1 auto' in b
def test_detail_crumb_real_name_no_orphan():
    assert 'v==="detail"' in A and 'curName()' in A.split('function label(v)')[1][:300]
    assert '#ph-detail .ph-back{display:none}' in block(A)
def test_toast_top_not_cover_card_or_input():
    b=block(A)
    assert '#toast.inflow{-webkit-line-clamp:none;overflow:visible;position:static' in b and 'el.classList.add("inflow")' in A
    assert 'body:has(.scrim.on) #toast{top:auto;bottom:18px}' in b
def test_placeholder_not_truncated():
    assert '$("#phInput").placeholder="跟"+curName()+"说…"' in A
def test_mobile_dark_system_live():
    assert 'prefers-color-scheme: dark' in A
    # b85: theme listener lives in host-settings (b84), assert there
    hs=(ROOT/'ui2-clean/assets/host-settings.js').read_text(encoding='utf-8')
    assert 'addEventListener("change"' in hs or "addEventListener('change'" in hs
def test_discover_chip_not_heavy():
    b=block(A)
    assert '.jc-apps-tools .chip.on{background:var(--surface-selected)' in b
    assert '.jc-apps-tools .jc-apps-q{flex:1 1 100%' in b
