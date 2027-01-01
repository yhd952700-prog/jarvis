"""Hughes 2027-01-01 rulings: faces get real clickable entries."""
FACES = ["voxcpm-check", "presidio-check", "opensandbox-check",
         "invokeai-check", "activepieces-check", "pi-check",
         "feishu-check", "channels-check"]


def test_catalog_and_examples_have_faces():
    from src.gateway.text_tools_api import _CATALOG, _EXAMPLES
    names = [c[0] for c in _CATALOG]
    for f in FACES:
        assert f in names and f in _EXAMPLES


def test_runners_return_status():
    from src.gateway import text_tools_api as api
    for f in FACES:
        fn = getattr(api, "_run_" + f.replace("-", "_"))
        out = fn("status", {})
        assert isinstance(out, dict) and out


def test_ruling_text_recorded():
    from src.common.voxcpm_tts_status import voxcpm_tts_status
    assert "dual-track" in str(voxcpm_tts_status())
