from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
HTML=(ROOT/'ui2-clean/index.html').read_text(encoding='utf-8')
def test_b82_block():
    assert '/*beauty6-b82*/' in HTML
def test_mobile_touch():
    assert '.jc-crumb-back{min-height:40px' in HTML
    assert 'jc-builtin-foot button,.jc-builtin-card button{min-height:40px' in HTML or '.jc-detail-btn{min-height:40px' in HTML
def test_ph_menu_not_lonely_row():
    assert '.ph-page-h{position:absolute' in HTML
def test_apps_chips_mobile_one_row():
    assert '.jc-apps-pills{flex-wrap:nowrap;overflow-x:auto' in HTML
def test_en_dark_no_truncate():
    assert 'html[lang=en] .side-head .space-sel{min-width:112px' in HTML
    assert 'html[lang=en] .side-foot' in HTML
def test_toast_above_input():
    assert '.toast{' in HTML.split('/*beauty6-b82*/')[1]
