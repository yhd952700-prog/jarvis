from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOC = ROOT / "docs" / "VOICE-RECOVER-20261226.md"


def test_voice_recover_registered():
    text = DOC.read_text(encoding="utf-8")
    for marker in (
        "092c82e08",
        "92b720731",
        "blob-identical",
        "voice_value.py",
        "not lost",
    ):
        assert marker in text
    assert (ROOT / "src" / "common" / "voice_value.py").is_file()
    assert (ROOT / "tests" / "test_voice_sweep_20261226.py").is_file()
