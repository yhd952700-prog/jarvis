"""TTS 面守卫：VoxCPM 选一证据、钉版、重活 Actions、状态如实。"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_status_honest():
    from src.common.voxcpm_tts_status import voxcpm_tts_status
    st = voxcpm_tts_status()
    assert st["licence"] == "Apache-2.0"
    assert st["pinned_version"] == "2.0.3"
    assert st["runs_voxcpm"] is False
    assert "CosyVoice" in st["note"]
    assert "Kokoro-82M stays" in st["note"]
    assert "zero self-built" in st["note"]


def test_heavy_poc_on_actions_only():
    wf = (ROOT / ".github/workflows/tts-verify.yml").read_text()
    assert "voxcpm==2.0.3" in wf
    assert "torch>=2.5,<2.16" in wf
    assert "download.pytorch.org/whl/cpu" in wf
    poc = (ROOT / "scripts/voxcpm_tts_poc.py").read_text()
    assert "openbmb/VoxCPM-0.5B" in poc
    assert "model.generate" in poc
    assert "rms" in poc


def test_not_runtime_dependency():
    # 锁冲突：传递约束 vs 核心 tomlkit/pillow 不可共解，extra
    # 为空，钉版只在隔离 workflow。
    import tomllib
    data = tomllib.loads((ROOT / "pyproject.toml").read_text())
    assert data["project"]["optional-dependencies"]["voxcpm"] == []
    doc = (ROOT / "docs/OSS-FACE-REPLACEMENT-20261231.md").read_text()
    assert "VoxCPM" in doc
    assert "CosyVoice" in doc
