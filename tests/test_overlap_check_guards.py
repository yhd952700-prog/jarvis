"""overlap-check 20261226: A57/B1/C44 recount guard, B15 gate honest."""
import ast, collections, json, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[1]
DOC = ROOT / "docs/GOVERNANCE-102-SURFACE-RECOUNT-20261221.md"
def test_recount_doc_current():
    t = DOC.read_text()
    assert "2026-12-26 复审" in t
    assert "A57/B1/C44=102" in t
    assert "剩余 B1 = B15" in t
def test_b15_b09_gate_honest():
    ap = json.loads((ROOT/"packaging/activepieces-manifest.json").read_text())
    assert ap["bundling"]["formal_package_built"] is False
    rs = json.loads((ROOT/"packaging/restic-manifest.json").read_text())
    assert rs["bundling"]["formal_package_built"] is False
    assert not (ROOT/"releases/latest").exists()
def test_no_second_frontend_tree():
    assert not (ROOT/"console").exists()
    assert not (ROOT/"console-src").exists()
def test_same_name_classes_zero():
    names = collections.Counter()
    for p in (ROOT/"src").rglob("*.py"):
        try: tree = ast.parse(p.read_text(errors="ignore"))
        except SyntaxError: continue
        for n in tree.body:
            if isinstance(n, ast.ClassDef): names[n.name] += 1
    dup = {k:v for k,v in names.items() if v > 1}
    assert dup == {}, dup
def test_duplicate_registries_unique():
    import re
    def defs(name):
        return [str(p.relative_to(ROOT)) for p in (ROOT/"src").rglob("*.py")
                if re.search(rf"^class {name}\b", p.read_text(errors="ignore"), re.M)]
    assert defs("APIKeyManager") == ["src/security/api_keys.py"]
    assert defs("ApiKeyManager") == []
    assert defs("PluginRegistry") == ["src/kernels/plugin/__init__.py"]
    assert defs("CostManager") == []  # repay4-next28: cost_manager deleted
    assert defs("ToolRegistry") == ["src/ai/tool_registry.py"]
    assert defs("BaseToolRegistry") == []
    assert defs("ToolExecutor") == []
    assert not (ROOT/"src/plugins/registry.py").exists()
