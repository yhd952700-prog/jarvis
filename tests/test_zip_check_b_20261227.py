"""zip-check-b 20261227 guards: shadow/invisible/consistency.

Residual faces (zip first batch + archive a/b judged faces not
redone): fullwidth/homoglyph/filler/noncharacter/pure-punctuation
spellings were second identities beside the canonical member,
label, root, pattern and marker key; marker shadow duplicate and
sensitive keys rode, -0.0 was non-canonical, and an evil Path
subclass hook ran in open_fresh_file echoing its text.
"""
import io
import json
import zipfile
from pathlib import Path

import pytest

from src.common.archive_value import (
    archive_relpath_or_none,
    judged_archive_patterns_or_none,
    judged_archive_roots_or_none,
    package_marker_or_none,
    package_version_or_none,
)
from src.common.zip_value import (
    backup_label_or_none,
    exact_text_or_none,
    member_key_or_none,
    open_fresh_file,
)
from src.desktop.diagnostics import verify_bundle
from src.voice import wake

SECRET = "sk-live-SECRETVALUE123456"


def test_member_shadow_identity_one_spelling():
    # Fullwidth is the canonical identity, never a second member.
    assert archive_relpath_or_none("ｓｒｃ/a.txt") == "src/a.txt"
    assert member_key_or_none("ｓｒｃ/a.txt") == \
        member_key_or_none("src/a.txt")
    assert archive_relpath_or_none("src/my  file.txt") == \
        "src/my file.txt"
    # Mixed-script homoglyph, filler, noncharacter, pure
    # punctuation and shadow reserved segments refuse.
    for bad in ("аdmin/a.txt", "src/a.txt\u2800", "src/a.txt\u3164",
                "src/a\ufdd0.txt", "src/a\ufffe.txt", "!!!/a.txt",
                "---/a.txt", "c\u043en.txt", "src/a.txt\u200d",
                "src/\u200da.txt", "src/a\u00a0.txt",
                "src\uff3cevil.txt"):
        assert archive_relpath_or_none(bad) is None, bad
    # Legitimate names keep: café, Chinese, symbol, pure
    # non-Latin, fullwidth punctuation canonicalised.
    assert archive_relpath_or_none("src/café.txt") is not None
    assert archive_relpath_or_none("报告/最终版.txt") is not None
    assert archive_relpath_or_none("src/★.txt") is not None
    assert archive_relpath_or_none("Москва/a.txt") is not None
    assert archive_relpath_or_none("报告（最终）.txt") == \
        "报告(最终).txt"


def test_label_shadow_identity():
    assert backup_label_or_none("ｂｋ") == "bk"
    assert backup_label_or_none("my  backup") == "my backup"
    for bad in ("аdmin", "a\u00a0b", "bk\u2800", "bk\u3164", "bk\ufffc",
                "bk\ufdd0", "bk\ufffe", "!!!", "---", "ＣＯＮ",
                "c\u043en", "bk\u200d"):
        assert backup_label_or_none(bad) is None, bad
    assert backup_label_or_none("café") == "café"
    assert backup_label_or_none("备份") == "备份"
    assert exact_text_or_none("a\ufdd0", 10) is None
    assert exact_text_or_none("a\u2800", 10) is None
    assert exact_text_or_none("abc", 10) == "abc"


def test_roots_patterns_shadow_dedupe():
    assert judged_archive_roots_or_none(["src", "ｓｒｃ"]) == ("src",)
    assert judged_archive_roots_or_none(["src\u2800"]) is None
    assert judged_archive_patterns_or_none(
        ["*.py", "＊.py"]) == ("*.py",)
    for bad in (["!!!"], ["*.py\u2800"], ["аdmin/*"]):
        assert judged_archive_patterns_or_none(bad) is None, bad


def test_marker_shadow_keys_and_consistency():
    def marker(obj):
        return package_marker_or_none(json.dumps(obj).encode())

    assert marker({"version": "1", "ｖｅｒｓｉｏｎ": "2"}) is None
    assert marker({"ｐａｓｓｗｏｒｄ": "x"}) is None
    assert marker({"pass word": "x"}) is None
    assert marker({"vеrsion": "1"}) is None
    assert marker({"!!!": "x", "version": "1"}) is None
    assert marker({"version": "1\u2800"}) is None
    assert marker({"version": "1", "note": "a\ufdd0"}) is None
    judged = marker({"version": "1", "n": -0.0})
    assert judged == {"version": "1", "n": 0.0}
    assert str(judged["n"]) == "0.0"
    assert package_version_or_none("１.0") == "1.0"
    assert package_version_or_none("1.0") == "1.0"


def test_open_fresh_evil_path_hook_never_runs(tmp_path):
    class EvilPath(Path):
        def __fspath__(self):
            raise RuntimeError(SECRET)

    with pytest.raises((TypeError, ValueError)) as exc:
        open_fresh_file(EvilPath(tmp_path) / "x.zip")
    assert SECRET not in str(exc.value)
    with open_fresh_file(tmp_path / "ok.zip") as handle:
        handle.write(b"x")
    assert (tmp_path / "ok.zip").read_bytes() == b"x"


def test_verify_and_wake_shadow_duplicates(tmp_path):
    bundle = tmp_path / "b.zip"
    with zipfile.ZipFile(bundle, "w") as zf:
        zf.writestr("SUMMARY.txt", "ok")
        zf.writestr("ＳＵＭＭＡＲＹ.txt", "evil")
        zf.writestr("diagnosis.json", "{}")
        zf.writestr("manifest.json", "{}")
    violations = verify_bundle(bundle)
    assert any("重复" in v for v in violations)

    class _Info:
        def __init__(self, filename):
            self.filename = filename
            self.file_size = 1
            self.external_attr = 0o100644 << 16

        def is_dir(self):
            return False

    class _Zip:
        def __init__(self, infos):
            self._infos = infos

        def infolist(self):
            return list(self._infos)

        def open(self, info, mode="r"):
            return io.BytesIO(b"x")

    dest = tmp_path / "dest"
    with pytest.raises(ValueError):
        wake._safe_extract_zip(
            _Zip([_Info("a.bin"), _Info("ａ.bin")]), dest)
