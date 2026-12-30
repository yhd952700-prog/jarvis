from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src/gateway/chat_tool_settings.py"


def test_chat_tool_settings_uses_atomic_write_authority():
    text = SRC.read_text(encoding="utf-8")
    assert "atomic_write_json" in text
    assert "mkstemp" not in text
    assert "os.replace" not in text
    assert "import tempfile" not in text


def test_chat_tool_settings_no_handrolled_payload():
    text = SRC.read_text(encoding="utf-8")
    assert "json.dumps(document" not in text
