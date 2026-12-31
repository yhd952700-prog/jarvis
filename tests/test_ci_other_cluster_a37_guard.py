"""ci-other-cluster-a37: four uncovered true reds from CI 52942131630.

node24: deployed-stack observability-loop runs the uvicorn gateway
(sidecar engines >=24.24.0 <25) with no setup-node, runner Node 22.
backend-a27: three verify_u51 scripts bare readlines() (unbounded).
other-a15: numeric_probe_fact authority became an import re-export;
guard only counted FunctionDef, so it red on its own authority.
shard33: text_tools oid-check direct base64.b64encode bypassed the
base64_codec sole authority (encode face; a31 fixed decode faces).
"""
import ast
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]


def test_observability_loop_pins_nvmrc_node():
    text = (ROOT / ".github/workflows/deployed-stack-verification.yml"
            ).read_text()
    pinned = (ROOT / ".nvmrc").read_text().strip()
    # Scope to the job: later jobs carry their own setup-node.
    block = re.split(r"\n  [A-Za-z0-9_-]+:\n",
                     text.split("observability-loop:", 1)[1])[0]
    assert "uvicorn src.gateway" in block
    assert re.findall(r"node-version:\s*'([^']+)'", block) == [pinned]


def test_verify_u51_scripts_bounded_line_reads():
    for name in ("verify_u51_external_anchor.py",
                 "verify_u51_inclusion_proof.py",
                 "verify_u51_transparency_anchor.py"):
        tree = ast.parse((ROOT / "scripts" / name).read_text())
        bare = [n.lineno for n in ast.walk(tree)
                if isinstance(n, ast.Call)
                and isinstance(n.func, ast.Attribute)
                and n.func.attr == "readlines"]
        assert bare == [], (name, bare)


def test_numeric_probe_fact_exported_from_count_value():
    tree = ast.parse((ROOT / "src/common/count_value.py").read_text())
    names = {n.name for n in tree.body if isinstance(n, ast.FunctionDef)}
    for n in tree.body:
        if isinstance(n, (ast.Import, ast.ImportFrom)):
            names |= {a.asname or a.name.split(".")[0] for a in n.names}
    assert "numeric_probe_fact" in names
    from src.common.count_value import numeric_probe_fact
    from src.common.money_amount import numeric_fact
    assert numeric_probe_fact is numeric_fact


def test_text_tools_no_direct_base64():
    tree = ast.parse(
        (ROOT / "src/gateway/text_tools_api.py").read_text())
    bad = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            bad += [a.name for a in node.names
                    if a.name == "base64" or a.name.startswith("base64.")]
        if isinstance(node, ast.ImportFrom) and node.module == "base64":
            bad.append("from base64 import")
        if isinstance(node, ast.Call) and \
                ast.unparse(node.func).startswith("base64."):
            bad.append(ast.unparse(node.func))
    assert bad == []
