"""path-check-f: device aliases, encoded/env/shadow-separator
component identities, overlong alias, padded path text, and
bounded legacy migration reads."""
from pathlib import Path

from src.common.path_value import (
    alias_component_or_none, component_or_none, path_text_or_none,
    store_filename_or_none)


def test_device_alias_stems_refused():
    for bad in ("CONIN$", "CONOUT$", "CLOCK$", "conin$.txt",
                "ＣＯＮＩＮ＄", "a/CLOCK$.db"):
        assert component_or_none(bad) is None, bad
        assert alias_component_or_none(bad) is None, bad
    assert store_filename_or_none("CONIN$/x.db") is None
    assert component_or_none("conin.txt") == "conin.txt"
    assert component_or_none("clock.txt") == "clock.txt"


def test_encoded_env_shadow_separator_components_refused():
    for bad in ("%2e%2e", "a..%2fevil", "%252e%252e", "a&#x2f;b",
                "&#46;&#46;", "file%3aads", "$HOME.txt",
                "${HOME}.txt", "%USERPROFILE%.txt", "a∕b.txt",
                "a⧵b.txt", "a╱b.txt", "％２ｅ％２ｅ"):
        assert component_or_none(bad) is None, bad
        assert alias_component_or_none(bad) is None, bad
    assert store_filename_or_none("%2e%2e/evil") is None
    assert store_filename_or_none("$HOME/x.db") is None
    # Real percent/dollar/ampersand names keep.
    assert component_or_none("100%_done.txt") == "100%_done.txt"
    assert component_or_none("price$5.txt") == "price$5.txt"
    assert component_or_none("fish & chips.txt") == "fish & chips.txt"
    assert alias_component_or_none("报告（最终）.txt") == "报告（最终）.txt"


def test_alias_component_byte_bound():
    assert alias_component_or_none("é" * 200 + ".txt") is None
    assert alias_component_or_none("a" * 300 + ".txt") is None
    assert alias_component_or_none("café.txt") == "café.txt"


def test_padded_path_text_refused():
    for bad in (" /tmp/x", "/tmp/x ", " /tmp/x ",
                "\u00a0/tmp/x", "/tmp/x\u2003"):
        assert path_text_or_none(bad) is None, repr(bad)
    assert path_text_or_none("/tmp/my dir/x.db") == "/tmp/my dir/x.db"
    assert path_text_or_none(Path("/tmp/x.db")) == "/tmp/x.db"


def test_legacy_migration_bounded_read(tmp_path, monkeypatch):
    from src.common import data_paths

    legacy = tmp_path / "legacy.db"
    legacy.write_bytes(b"x" * 64)
    new = tmp_path / "new.db"
    monkeypatch.setattr(data_paths, "_MAX_LEGACY_MIGRATION_BYTES", 16)
    assert data_paths.migrate_legacy_store_file(str(new), str(legacy)) is False
    assert not new.exists()
    monkeypatch.setattr(data_paths, "_MAX_LEGACY_MIGRATION_BYTES", 1024)
    assert data_paths.migrate_legacy_store_file(str(new), str(legacy)) is True
    assert new.read_bytes() == b"x" * 64
