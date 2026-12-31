"""task-check-j guards: synonym secret labels, shadow keys, Zl/Zp."""
from src.common.task_value import task_mapping, task_text

S = "Xk9mQ2wZ8pL4nR7t"


def test_synonym_secret_rides_no_task_text():
    for label in ("magic_link", "invite_code", "reset_code",
                  "verification_code", "session_token",
                  "private_key", "client_secret"):
        assert task_text(f"{label} {S}") == ""
    assert task_text("password manager review") == \
        "password manager review"
    assert task_text("token count is 3") == "token count is 3"


def test_synonym_secret_rides_no_mapping_value():
    out = task_mapping({"a": f"magic_link {S}",
                        "b": {"note": f"invite_code {S}"},
                        "c": [f"reset_code {S}", "ok"],
                        "prose": "password manager review"})
    assert out["a"] is None
    assert out["b"]["note"] is None
    assert S not in str(out["c"]) and "ok" in out["c"]
    assert out["prose"] == "password manager review"
    long_out = task_mapping({"n": "y " * 5000 + f"magic_link {S}"})
    assert long_out["n"] is None


def test_shadow_duplicate_keys_one_identity():
    out = task_mapping({"enabled": True, "enabled。": False,
                        "[enabled]": False, "«enabled»": False})
    assert out == {"enabled": True}
    assert task_mapping({"[enabled]": True}) == {"enabled": True}
    assert task_mapping({"enabled。": True}) == {"enabled": True}
    assert task_mapping({"«enabled»": True}) == {"enabled": True}
    nested = task_mapping({"outer": {"enabled": True,
                                     "[enabled]": False}})
    assert nested == {"outer": {"enabled": True}}


def test_line_paragraph_separators_drop_mapping_text():
    out = task_mapping({"a": "x\u2028y", "b": "x\u2029y",
                        "ok": "line one\nline two"})
    assert out["a"] is None and out["b"] is None
    assert out["ok"] == "line one\nline two"
