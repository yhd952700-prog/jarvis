"""ci-other-cluster-b19: lone-surrogate text must not crash judgement faces.

JSON "\\ud800" parses to a lone surrogate in Python; every pure-text
judgement face promising garbage -> fallback/None/documented ValueError
crashed in encode("utf-8")/quote() instead. Benign text unchanged.
"""
import pytest

from src.common.export_value import judged_content
from src.common.filename_sanitize import safe_filename
from src.common.filename_value import (
    cap_filename, clean_download_name, disposition_attachment,
    single_component_name)
from src.common.migration_value import sqlite_ro_uri, sqlite_url_for_path
from src.common.mutex_value import mutex_instance_digest
from src.common.trial_value import dir_key

S = "\ud800x.txt"


def test_filename_faces_surrogate():
    assert single_component_name(S) is None
    assert single_component_name("ok.txt") == "ok.txt"
    assert cap_filename(S) == "x.txt"
    assert cap_filename("报告.pdf") == "报告.pdf"
    assert clean_download_name(S) == "x.txt"
    assert clean_download_name("\ud800") == "download"
    head = disposition_attachment(S)
    assert head.startswith('attachment; filename="')
    assert "\ud800" not in head and "%3F" in head
    assert disposition_attachment("a b.txt") == \
        'attachment; filename="a b.txt"'
    assert safe_filename(S) is None


def test_export_mutex_migration_surrogate():
    with pytest.raises(ValueError, match="导出文件内容形状无效"):
        judged_content(S)
    assert judged_content("abc") == b"abc"
    assert mutex_instance_digest("C:/Users/\ud800/Data") is None
    assert mutex_instance_digest("C:/Users/Alice/Data")
    assert sqlite_ro_uri("/tmp/\ud800.db") == "file:?mode=ro"
    assert sqlite_ro_uri("/tmp/a b.db") == "file:/tmp/a%20b.db?mode=ro"
    assert sqlite_url_for_path("/tmp/\ud800.db") is None
    assert sqlite_url_for_path("/tmp/a.db") == "sqlite:////tmp/a.db"


def test_dir_key_surrogate_distinct():
    a, b = dir_key("bot\ud800"), dir_key("bot\ud801")
    assert a != b and a.startswith("bot-")
    assert dir_key("bot1") == "bot1"
