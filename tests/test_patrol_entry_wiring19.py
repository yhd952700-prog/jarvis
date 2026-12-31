"""patrol-entry-wiring19: vobject vcard-check daily entry guard."""
import json

from src.gateway.text_tools_api import (
    TextToolRunRequest,
    get_catalog,
    run_tool,
)

VC = (
    "BEGIN:VCARD\nVERSION:3.0\nFN:Secret Name\n"
    "EMAIL;TYPE=WORK:secret@example.com\nTEL:+123456\n"
    "ORG:SecretCo\nEND:VCARD\n"
    "BEGIN:VCARD\nVERSION:4.0\nFN:Other Secret\n"
    "EMAIL:other@example.com\nEND:VCARD\n"
)


def test_vcard_check_in_catalog_connected():
    cat = get_catalog()
    tool = [t for t in cat["tools"] if t["id"] == "vcard-check"]
    assert len(tool) == 1
    assert tool[0]["api_connected"] and tool[0]["frontend_connected"]
    assert tool[0]["library"] == "vobject"
    assert cat["api_pending"] == 0
    ids = [t["id"] for t in cat["tools"]]
    assert "geojson-check" in ids and "ris-check" in ids


def test_vcard_check_runs_and_fails_closed():
    out = run_tool("vcard-check",
                   TextToolRunRequest(text=VC, options={}))
    result = out["result"]
    assert result == {
        "card_count": 2,
        "versions": ["3.0", "4.0"],
        "field_names": ["EMAIL", "FN", "ORG", "TEL", "VERSION"],
        "field_count": 8,
        "email_count": 2,
        "tel_count": 1,
        "cards": [
            {"field_names": ["EMAIL", "FN", "ORG", "TEL", "VERSION"],
             "field_count": 5},
            {"field_names": ["EMAIL", "FN", "VERSION"],
             "field_count": 3},
        ],
    }
    assert "Secret" not in json.dumps(result)
    assert "example.com" not in json.dumps(result)
    bad = ["", "hello", "BEGIN:VCARD\nEND:VCARD\n",
           "BEGIN:VCALENDAR\nVERSION:2.0\nEND:VCALENDAR\n",
           "BEGIN:VCARD\nVERSION:3.0\nEND:VCARD\n"]
    for text in bad:
        try:
            run_tool("vcard-check",
                     TextToolRunRequest(text=text, options={}))
        except Exception as exc:
            assert getattr(exc, "status_code", None) == 400, text
        else:
            raise AssertionError(f"bad input accepted: {text!r}")
    try:
        run_tool("vcard-check",
                 TextToolRunRequest(text=VC, options={"bogus": 1}))
    except Exception as exc:
        assert getattr(exc, "status_code", None) == 400
    else:
        raise AssertionError("bogus options accepted")
    from src.common.vcard_summary import summarize_vcard

    assert summarize_vcard("x" * 100001) is None
    assert summarize_vcard(None) is None
