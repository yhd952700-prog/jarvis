"""微调面守卫：LLaMA-Factory 选一证据、钉版、重活 Actions、状态如实。"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_status_honest():
    from src.common.llamafactory_status import llamafactory_status
    st = llamafactory_status()
    assert st["licence"] == "Apache-2.0"
    assert st["pinned_version"] == "0.9.5"
    assert st["runs_llamafactory"] is False
    assert "Unsloth" in st["note"]
    assert "AGPL-3.0" in st["note"]
    assert "zero self-built" in st["note"]


def test_heavy_poc_on_actions_only():
    wf = (ROOT / ".github/workflows/finetune-verify.yml").read_text()
    closure = (ROOT / "packaging/ci-finetune-poc-requirements.txt").read_text()
    assert "llamafactory==0.9.5" in closure  # pin lives in hashed closure
    assert "ci-finetune-poc-requirements.txt" in wf
    assert "--require-hashes" in wf
    assert "download.pytorch.org/whl/cpu" in wf  # CPU torch, no CUDA payload
    poc = (ROOT / "scripts/llamafactory_poc.py").read_text()
    assert "llamafactory-cli" in poc
    assert "NOT_VERIFIED" in poc
    assert "adapter_model" in poc


def test_closure_no_critical_orjson_or_old_pillow():
    # tools-verify grype Critical 2027-01-01: orjson 3.13.0 has no
    # fixed version and pillow 11.3.0 is fixed in 13.0.0; the syft
    # dir:. scan surface includes this isolated POC closure, so it
    # must stay clean rather than be excluded from the scan.
    import re
    closure = (ROOT / "packaging/ci-finetune-poc-requirements.txt").read_text()
    pkgs = dict(re.findall(r"^([a-z0-9_.-]+)==([^\s\\]+)", closure, re.M))
    assert "orjson" not in pkgs
    assert pkgs["pillow"] == "13.0.0"
    assert pkgs["llamafactory"] == "0.9.5"


def test_not_runtime_dependency():
    # 锁冲突：av<=16 vs 核心 av>=18.1，extra 为空，钉版只在隔离
    # workflow。
    import tomllib
    data = tomllib.loads((ROOT / "pyproject.toml").read_text())
    assert data["project"]["optional-dependencies"]["llamafactory"] == []
    doc = (ROOT / "docs/OSS-FACE-REPLACEMENT-20261231.md").read_text()
    assert "LLaMA-Factory" in doc
    assert "Unsloth" in doc
