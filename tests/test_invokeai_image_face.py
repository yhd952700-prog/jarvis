"""图像面守卫：InvokeAI 选一证据、钉版、重活 Actions、状态如实。"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_status_honest():
    from src.common.invokeai_status import invokeai_status
    st = invokeai_status()
    assert st["licence"] == "Apache-2.0"
    assert st["pinned_version"] == "7.0.1"
    assert st["runs_invokeai"] is False
    assert "ComfyUI" in st["note"]
    assert "GPL-3.0" in st["note"]
    assert "zero self-built" in st["note"]


def test_heavy_poc_on_actions_only():
    wf = (ROOT / ".github/workflows/image-verify.yml").read_text()
    assert "invokeai==7.0.1" in wf
    assert "--torch-backend=cpu" in wf
    assert "uv venv" in wf
    poc = (ROOT / "scripts/invokeai_poc.py").read_text()
    assert "invokeai-web" in poc
    assert "NOT_VERIFIED" in poc
    assert "/docs" in poc


def test_not_runtime_dependency():
    pyproject = (ROOT / "pyproject.toml").read_text()
    assert "invokeai==7.0.1" in pyproject  # optional extra pin only
    doc = (ROOT / "docs/OSS-FACE-REPLACEMENT-20261231.md").read_text()
    assert "InvokeAI" in doc
    assert "ComfyUI" in doc
