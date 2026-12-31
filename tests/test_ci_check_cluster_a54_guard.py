"""ci-check-cluster-a54: evil str hooks never run on restart /
boot / database / deliverable / portable / probe judgement faces.

isinstance(str) then strip()/len()/encode() let an evil subclass
decide whether judgement crashes; exact-type judgement reads
garbage defaults (or the house ValueError) instead. Normal
values unchanged.
"""
import pytest

from src.common import boot_value as b
from src.common import database_value as db
from src.common import deliverable_value as d
from src.common import portable_value as p
from src.common import probe_value as pr
from src.common import restart_value as r


class EvilStr(str):
    def _boom(self, *a, **k):
        raise RuntimeError("evil hook")

    __len__ = __iter__ = __bool__ = __contains__ = __getitem__ = _boom
    strip = lstrip = rstrip = lower = upper = split = encode = _boom
    startswith = endswith = replace = _boom


EVIL = EvilStr("x")


def test_restart_boot_faces_read_garbage():
    assert r.judged_escalated_window(EVIL) is None
    assert r.judged_error_text(EVIL) is None
    assert r.judged_address(EVIL) == ""
    assert r.judged_state_label(EVIL) == "unknown"
    assert r.judged_address(" 127.0.0.1 ") == "127.0.0.1"
    assert r.judged_state_label(" Running ") == "running"
    assert b.judged_command(EVIL) is None
    assert b.judged_value_name(EVIL) is None
    assert b.open_browser_flag(EVIL) is False
    assert b.judged_command("jarvis.exe --open-browser") is not None
    assert b.open_browser_flag("jarvis.exe --open-browser") is True


def test_database_deliverable_faces_read_garbage():
    for fn in (db.schema_text_or_raise, db.identifier_or_raise,
               db.column_ddl_or_raise, db.synchronous_or_raise):
        with pytest.raises(ValueError):
            fn(EVIL)
    assert db.schema_text_or_raise("CREATE TABLE t (a INT)") is not None
    assert db.identifier_or_raise("table_1") == "table_1"
    assert db.synchronous_or_raise(" normal ") == "NORMAL"
    assert d.key_or_none(EVIL) is None
    assert d.bounded_text_or_none(EVIL, 10) is None
    assert d.token_or_empty(EVIL) == ""
    assert d.person_id_or_empty(EVIL) == ""
    assert d.key_or_none(" key ") == "key"
    assert d.token_or_empty(" Token ") == "token"
    assert d.person_id_or_empty(" person ") == "person"


def test_portable_probe_faces_read_garbage():
    assert p.judged_labels(EVIL) == []
    assert p.judged_scan_bytes(EVIL) is None
    assert p.judged_scan_texts(EVIL) == []
    assert p.judged_labels(" label ") == [" label "]
    assert p.judged_scan_bytes("abc") == b"abc"
    assert pr.probe_host_or_none(EVIL) is None
    assert pr.lan_ip_or_none(EVIL) is None
    assert pr.owner_label_text(EVIL) == ""
    assert pr.probe_host_or_none(" example.com ") == "example.com"
    assert pr.lan_ip_or_none("192.168.1.5") == "192.168.1.5"
    assert pr.owner_label_text(" a  b ") == "a b"
