from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
DOC=ROOT/"docs/architecture/Architect-Architecture-v3.0.md"
def test_architecture_no_dead_identity_as_current():
    bad=[l for l in DOC.read_text(encoding="utf-8").splitlines() if "src/identity" in l and "已真删" not in l]
    assert bad==[], bad
def test_architecture_names_live_authorities():
    t=DOC.read_text(encoding="utf-8")
    assert "src/kernels/identity/" in t and "src/permission_center/" in t
