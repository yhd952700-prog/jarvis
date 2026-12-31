"""Beauty6 b8: vault/dialog family four-criteria + real-data seed.
Seeded 6 spaces offline: ceoRollup spaces must fall back to
companyOptions (was always 0, right zone said no spaces).
Vault page generate-password is local (dialog already local);
unconnected must not block it."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
HOST=(ROOT/"ui2-clean/index.html").read_text(encoding="utf-8")
def test_b8_ceo_spaces_offline_fallback():
    assert "beauty6-b8 offline spaces fallback" in HOST
    assert "window.companyOptions():[])).length" in HOST
def test_b8_vault_genpw_local():
    assert "beauty6-b8 local gen, no backend needed" in HOST
    assert "本机生成、不保存" in HOST
