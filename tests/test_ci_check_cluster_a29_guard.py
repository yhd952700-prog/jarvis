"""check a29: evil-eq dict keys / list elements must not crash judgement.

Dict-key faces compared keys with ==/in before any exact-str check, so a
key whose __eq__ raises crashed out of the garbage contract (backup
params None, exam keys refused, dropbox ValueError, privacy fail-closed
True); invoice distinct-membership likewise.  Typed-str faces
(identity_edge_refused, installed_version_or_none) are caller contract,
untouched.
"""
from src.common.backup_value import judged_backup_params
from src.common.distill_value import exam_item_keys_refused
from src.common.dropbox_value import dbx_settings_or_raise
from src.common.invoice_value import invoice_single_value_or_none
from src.common.privacy_value import (has_plaintext_key_field,
                                      has_secret_text_field)


class _EvilEq:
    def __eq__(self, other):
        raise RuntimeError("eq boom")

    def __hash__(self):
        return 42


def test_evil_eq_keys_read_garbage():
    assert judged_backup_params({_EvilEq(): 1}) is None
    assert exam_item_keys_refused({_EvilEq(): 1}) is True
    try:
        dbx_settings_or_raise({_EvilEq(): 1})
    except ValueError:
        pass
    else:
        raise AssertionError("dropbox evil key not refused")
    assert invoice_single_value_or_none([_EvilEq(), "a"]) is None
    assert invoice_single_value_or_none(["a", _EvilEq()]) is None


def test_privacy_evil_key_fail_closed():
    # nested evil key beside a plaintext field: still judged, no crash
    row = {"a": {_EvilEq(): 1, "api_key": "x"}}
    assert has_plaintext_key_field(row) is True
    assert has_secret_text_field({_EvilEq(): {"note": "ok"}}) in (True, False)


def test_benign_unchanged():
    assert judged_backup_params({"note": "x"}) == {"note": "x"}
    assert dbx_settings_or_raise({"access": "viewer"}) == {"access": "viewer"}
    assert invoice_single_value_or_none(["a", "a"]) == "a"
    assert invoice_single_value_or_none(["a", "b"]) is None
    assert has_plaintext_key_field({"key_id": "abc"}) is False
