"""Gateway gate-fixture guards (orphan cluster39, 20261230).

Endpoints call the consolidated _read_gate/_write_gate aliases
(space_guard single authority). Test fixtures that patch only
require_space_context leave the real gate in place, so every
s1/s2 request 404s (CI 52920303145: tech 6, life 5 FAILED; the
same fixture shape sat in biz/data/intelligence/office).
Pin: every gateway api module using the aliases has its test
fixture patching both aliases.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

PAIRS = {
    "biz_api": "test_biz_gateway.py",
    "data_api": "test_data_gateway_ui.py",
    "intelligence_api": "test_intelligence_gateway_ui.py",
    "life_api": "test_life_gateway_ui.py",
    "office_api": "test_office_gateway_ui.py",
    "tech_cluster_api": "test_tech_cluster_gateway_ui.py",
}


def test_gateway_fixtures_patch_both_gate_aliases():
    assert len(PAIRS) >= 6
    for api, test_name in PAIRS.items():
        api_src = (ROOT / "src" / "gateway" / f"{api}.py").read_text(
            encoding="utf-8")
        assert "_read_gate" in api_src and "_write_gate" in api_src, api
        test_src = (ROOT / "tests" / test_name).read_text(
            encoding="utf-8")
        assert f'setattr({api}, "_read_gate"' in test_src, test_name
        assert f'setattr({api}, "_write_gate"' in test_src, test_name
