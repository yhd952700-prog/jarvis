import re
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
DOC = ROOT / "docs/architecture/Architect-Architecture-v3.0.md"

def _module_heads():
    heads = []
    for line in DOC.read_text(encoding="utf-8").splitlines():
        if line.startswith("- **Modules**:"):
            heads.append(line.split("（")[0])
    return heads

def test_architecture_modules_lines_name_only_existing_paths():
    heads = _module_heads()
    assert len(heads) == 8, heads
    bad = []
    for head in heads:
        for tok in re.findall(r"`([^`]+)`", head):
            if "/" not in tok or "{" in tok:
                continue
            if not (ROOT / tok.rstrip("/")).exists():
                bad.append(tok)
    assert bad == [], bad

def test_architecture_modules_name_live_authorities():
    heads = "\n".join(_module_heads())
    assert "src/kernels/audit/" in heads
    assert "ui2-workbench/" in heads
