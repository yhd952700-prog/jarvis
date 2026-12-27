"""path-check 2026-12-27: data_paths/glob/dot_path/quote residual shapes."""

import pytest

from src.common.data_paths import (
    default_data_file,
    effective_store_read_path,
    legacy_store_filename,
    migrate_legacy_store_file,
    resolve_store_path,
    workspace_store_path,
)
from src.common.dot_path import MISSING, resolve_dot_path
from src.common.path_glob import protected_path_match
from src.common.path_quote import quote_path_segments, quote_segment

SECRET = "secret-hook-value"


class EvilStr(str):
    def __new__(cls, v="x"):
        return super().__new__(cls, v)

    def __str__(self):
        raise RuntimeError(SECRET)

    def split(self, *a, **k):
        raise RuntimeError(SECRET)

    def startswith(self, *a, **k):
        raise RuntimeError(SECRET)


class EvilDict(dict):
    def __getitem__(self, k):
        raise RuntimeError(SECRET)


def test_store_filename_cannot_escape_data_root(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_DATA_DIR", str(tmp_path))
    monkeypatch.delenv("JARVIS_WORKSPACE_ROOT", raising=False)
    for bad in ("../../evil.db", "/etc/passwd", "..\\evil.db", "a/../../evil",
                {"api_key": SECRET}, None, EvilStr("x.db"), "x" * 5000,
                "a\x00b", "", ".", "..", "C:\\evil.db"):
        with pytest.raises(ValueError) as exc:
            resolve_store_path(bad, "legacy.db")
        assert SECRET not in str(exc.value)
    assert resolve_store_path("sub/x.db", "legacy.db") == str(tmp_path / "sub/x.db")
    with pytest.raises(ValueError):
        default_data_file("../evil")
    with pytest.raises(ValueError):
        workspace_store_path("../../evil")


def test_store_flags_env_and_legacy_judged(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("JARVIS_WORKSPACE_ROOT", str(tmp_path / "ws"))
    with pytest.raises(ValueError):
        resolve_store_path("x.db", "legacy.db", workspace="false")
    with pytest.raises(ValueError):
        resolve_store_path("x.db", "legacy.db", env_var={"k": SECRET})
    monkeypatch.delenv("JARVIS_DATA_DIR")
    monkeypatch.delenv("JARVIS_WORKSPACE_ROOT")
    with pytest.raises(ValueError) as exc:
        resolve_store_path("x.db", {"k": SECRET})
    assert SECRET not in str(exc.value)
    with pytest.raises(ValueError):
        legacy_store_filename(EvilStr("jarvis_x"))
    assert legacy_store_filename("jarvis_x") == "liuhao_x"
    assert migrate_legacy_store_file({"k": SECRET}, str(tmp_path / "no")) is False
    with pytest.raises(ValueError):
        effective_store_read_path({"k": SECRET}, None)
    # Oversized legacy file is not read whole into memory.
    big = tmp_path / "big.db"
    with open(big, "wb") as fh:
        fh.truncate(600 * 1024 * 1024)
    assert migrate_legacy_store_file(str(tmp_path / "new.db"), str(big)) is False
    assert not (tmp_path / "new.db").exists()


def test_glob_garbage_fails_closed_protected():
    assert protected_path_match("d", "data") is False  # bare str = one pattern
    assert protected_path_match("data/x", "data") is True
    assert protected_path_match("data/x", None) is True
    assert protected_path_match({"api_key": SECRET}, ["data"]) is True
    assert protected_path_match("data/x", [{"api_key": SECRET}]) is True
    assert protected_path_match(EvilStr("data/x"), ["data"]) is True
    assert protected_path_match("data/x", ["a" * 5000]) is True
    assert protected_path_match("../secret.pem", ["*.pem"]) is True
    assert protected_path_match("data/x", ["data"]) is True
    assert protected_path_match("src/x", ["data"]) is False
    assert protected_path_match("", ["data"]) is False


def test_dot_path_hooks_and_flags_judged():
    assert resolve_dot_path(EvilDict({"a": 1}), "a") == 1
    assert resolve_dot_path({"a": [10, 20]}, "a.1", allow_sequence="false") is MISSING
    assert resolve_dot_path({"a": [10, 20]}, "a.1", allow_sequence=True) == 20
    assert resolve_dot_path({"a": 1}, ".a", skip_empty="false") is MISSING
    assert resolve_dot_path({"a": 1}, EvilStr("a")) is MISSING
    assert resolve_dot_path({"a": 1}, ".".join(["a"] * 1000)) is MISSING
    assert resolve_dot_path({"a": {"b": 2}}, "a.b") == 2


def test_quote_garbage_never_rides_url():
    for bad in ({"api_key": SECRET}, None, EvilStr("x"), "\ud800x",
                "a" * 20000, True, ["x"]):
        with pytest.raises(ValueError) as exc:
            quote_segment(bad)
        assert SECRET not in str(exc.value)
    assert quote_segment("a/b?c") == "a%2Fb%3Fc"
    assert quote_segment("..") == "%2E%2E"
    assert quote_segment(42) == "42"
    assert quote_path_segments("owner/re po") == "owner/re%20po"
    with pytest.raises(ValueError):
        quote_path_segments({"api_key": SECRET})
