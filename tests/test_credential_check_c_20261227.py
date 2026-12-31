"""credential-check-c 20261227 guards: provider-key raise bypass,
credential-file clear/register residual, credential_value exact shapes."""
from types import SimpleNamespace as NS

from src.common import credential_value as cv
from src.computer.terminal import credential_files as cf
from src.integrations.hermes.skills_guard_credentials import (
    code_views, raise_provider_key_reads)

SECRET = "sk-fake-secret-value"


def _finding(line=1):
    return NS(pattern_id="python_getenv_secret", severity="medium",
              line=line, description="x")


def test_provider_key_literal_forms_raised():
    forms = [
        'x=os.getenv("OPENAI_API_KEY")',
        'x=os.getenv("OPENAI_"+"API_KEY")',
        'x=os.getenv("OPENAI_API_" "KEY")',
        'x=os.getenv(("OPENAI_API_KEY"))',
        'x=os.getenv("""OPENAI_API_KEY""")',
        'x=os.getenv(key="OPENAI_API_KEY")',
        r'x=os.getenv("\x4fPENAI_API_KEY")',
        'x=os.environ.get("OPENAI_"+"API_KEY")',
        'x=os.environ.get(key="OPENAI_API_KEY")',
        'x=os.environ["OPENAI_"+"API_KEY"]',
        "x=os.environ[('OPENAI_API_KEY')]",
    ]
    for line in forms:
        f = _finding()
        raise_provider_key_reads([f], [line])
        assert f.pattern_id == "provider_key_env_read", line
        assert f.severity == "high", line


def test_own_key_and_default_not_raised():
    for line in [
        'x=os.getenv("MY_API_KEY")',
        'x=os.getenv("MY_"+"API_KEY")',
        'x=os.getenv("MY_API_KEY", "OPENAI_API_KEY")',
        'x=os.getenv("OPENAI_API_KEY_BACKUP")',
    ]:
        f = _finding()
        raise_provider_key_reads([f], [line])
        assert f.pattern_id == "python_getenv_secret", line
        assert f.severity == "medium", line


def test_raise_garbage_shapes_fail_closed_not_crash():
    # Invalid line/mask cannot prove the read is the skill's own key:
    # escalate instead of wrapping to another line or crashing the scan.
    for line_no, lines, in_text in [
        (0, ['x=os.getenv("OPENAI_API_KEY")'], None),
        (-1, ['x=os.getenv("OPENAI_API_KEY")', "y=2"], None),
        (999, ["x=1"], None),
        (True, ['x=os.getenv("OPENAI_API_KEY")'], None),
        (1, "x=os.getenv('OPENAI_API_KEY')", None),
        (1, [['x=os.getenv("OPENAI_API_KEY")']], None),
    ]:
        f = _finding(line_no)
        raise_provider_key_reads([f], lines, in_text)
        assert f.severity == "high", (line_no, lines)
    # Invalid mask: provider name in code position still raises, no crash.
    for in_text in ([], [bytearray(2)], "mask", [None]):
        f = _finding()
        raise_provider_key_reads(
            [f], ['x=os.getenv("OPENAI_API_KEY")'], in_text)
        assert f.severity == "high", in_text
    # Garbage findings container/items: no crash, nothing invented.
    raise_provider_key_reads("abc", ["x=1"])
    raise_provider_key_reads([None, 1, NS()], ["x=1"])
    raise_provider_key_reads(None, None)


def test_code_views_garbage_lines_read_none():
    assert code_views("abc") is None
    assert code_views(None) is None
    assert code_views([["x"]]) is None
    assert code_views([123]) is None
    view = code_views(['x = "a(b)"  # comment ('])
    assert view is not None and len(view[0]) == 1


def test_credential_files_clear_garbage_no_wipe(tmp_path):
    cf.clear_credential_files()
    try:
        assert cf.register_credential_file("s1", tmp_path, "a.key")
        assert cf.register_credential_file("s2", tmp_path, "b.key")
        for garbage in (0, False, None, ["s1"], {"s1": 1}):
            cf.clear_credential_files(garbage)
            assert cf.credential_files_for("s1") == ["a.key"], garbage
            assert cf.credential_files_for("s2") == ["b.key"], garbage
        cf.clear_credential_files("s1")
        assert cf.credential_files_for("s1") == []
        assert cf.credential_files_for("s2") == ["b.key"]
    finally:
        cf.clear_credential_files()


def test_credential_files_register_normalized_and_dir_rejected(tmp_path):
    cf.clear_credential_files()
    try:
        assert cf.register_credential_file("s1", tmp_path, "./a.key")
        assert cf.register_credential_file("s1", tmp_path, "a.key")
        assert cf.register_credential_file("s1", tmp_path, "x//./a.key")
        assert cf.credential_files_for("s1") == ["a.key", "x/a.key"]
        plain = tmp_path / "afile"
        plain.write_text("x")
        assert not cf.register_credential_file("s2", plain, "a.key")
        sub = tmp_path / "subdir"
        sub.mkdir()
        assert not cf.register_credential_file("s1", tmp_path, "subdir")
    finally:
        cf.clear_credential_files()


def test_credential_value_exact_shapes():
    class EvilInt(int):
        def __le__(self, other):
            return True

        def __ge__(self, other):
            return True

    assert cv.iterations_or_none(EvilInt(10 ** 12)) is None
    assert cv.iterations_or_none(600_000) == 600_000

    class EvilBytes(bytes):
        pass

    assert cv.salt_or_none(EvilBytes(b"12345678")) is None
    assert cv.salt_or_none(b"12345678") == b"12345678"
    assert cv.principal_or_empty("alice\ud800") == ""
    assert cv.vault_name_or_empty("k\ud800") == ""
    assert cv.secret_or_empty("pw\ud800") == ""
    assert cv.secret_or_empty("pw with spaces") == "pw with spaces"
    assert cv.json_object_no_dup_or_none('{"a": NaN}') is None
    assert cv.json_object_no_dup_or_none('{"a": Infinity}') is None
    assert cv.json_object_no_dup_or_none('{"a": 1}') == {"a": 1}

    class EvilPath:
        def __fspath__(self):
            raise RuntimeError(SECRET)

    assert cv.data_dir_or_none(EvilPath()) is None
    assert cv.data_dir_or_none("/tmp/x") == "/tmp/x"

    class EvilEq:
        def __eq__(self, other):
            return True

        __hash__ = object.__hash__

    payload = {"version": 1, "principal": "a", "secret": "pw",
               "sid": EvilEq()}
    assert cv.auto_login_payload_or_none(payload, 1) is None
    ok = {"version": 1, "principal": "a", "secret": "pw", "sid": ""}
    assert cv.auto_login_payload_or_none(ok, 1)["sid"] == ""

    class EvilFloat(float):
        pass

    assert cv.login_timeout_or_none(EvilFloat(5)) is None
    assert cv.login_timeout_or_none(5) == 5.0
