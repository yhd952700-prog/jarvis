"""ci-check-cluster-a49: dict-subclass hooks never run in judged faces.

Evil dict subclasses overriding items/keys/values/len/iter/getitem
raised RuntimeError out of 19 judged faces (probe: 440 modules,
5028 baseline faces, 52448 evil-hook calls, 45 hit faces; this
batch is the dict-hook family). Stored-value reads via
dict.items/dict.__len__ keep legitimate subclasses (OrderedDict)
working; json round-trip faces fail closed on hook errors.
"""
from collections import OrderedDict

import pytest

from src.common.chat_connect_value import clean_enabled_map
from src.common.crm_value import json_bounded_or_raise
from src.common.election_value import judged_candidates
from src.common.hub_value import extra_params_or_empty
from src.common.install_value import install_hashes
from src.common.launch_value import judged_env
from src.common.patch_value import json_safe
from src.common.planner_value import requirements_or_none
from src.common.selfmod_value import extra_or_empty, hashes_or_empty
from src.common.shell_cli_value import variables_clean
from src.common.shutdown_value import adapter_items
from src.common.sms_value import sms_extra_value
from src.common.snapshot_value import clean_key_tables
from src.common.tally_value import judged_expected
from src.common.upgrade_value import judged_expected_tables
from src.common.verification_value import judged_context
from src.common.warning_value import tags_or_none
from src.common.wordpress_value import wp_avatar_urls_value


class EvilDict(dict):
    def items(self):
        raise RuntimeError("items")

    def keys(self):
        raise RuntimeError("keys")

    def values(self):
        raise RuntimeError("values")

    def __len__(self):
        raise RuntimeError("len")

    def __iter__(self):
        raise RuntimeError("iter")

    def __contains__(self, key):
        raise RuntimeError("contains")

    def __getitem__(self, key):
        raise RuntimeError("getitem")

    def get(self, key, default=None):
        raise RuntimeError("get")


FACES = [
    (clean_enabled_map, {" A ": True}),
    (judged_candidates, {"n1": {"last_heartbeat": 1000.0}}),
    (extra_params_or_empty, {"k": "v"}),
    (install_hashes, {"a.py": "a" * 64}),
    (judged_env, {"K": "v"}),
    (json_safe, {"k": 1}),
    (requirements_or_none, {"k": ["a"]}),
    (extra_or_empty, {"k": 1}),
    (hashes_or_empty, {"k": "abc"}),
    (variables_clean, {"PATH": "/bin"}),
    (adapter_items, {"a": 1}),
    (clean_key_tables, {"db": ["t"]}),
    (judged_expected, {"db": ["t"]}),
    (judged_expected_tables, {"/tmp/x.db": ["t"]}),
    (judged_context, {"k": "v"}),
    (tags_or_none, {"k": "v"}),
    (wp_avatar_urls_value, {"48": "https://example.com/a.png"}),
]


def test_evil_dict_hooks_never_run_stored_data_read():
    for face, payload in FACES:
        assert face(EvilDict(payload)) == face(dict(payload)), face
        assert face(OrderedDict(payload)) == face(dict(payload)), face


def test_json_round_trip_faces_fail_closed_on_hooks():
    assert sms_extra_value(EvilDict({"k": "v"})) == {}
    assert sms_extra_value({"k": "v"}) == {"k": "v"}
    with pytest.raises(ValueError):
        json_bounded_or_raise(EvilDict({"k": 1}), "fam", "what")
    assert json_bounded_or_raise({"k": 1}, "fam", "what") == {"k": 1}
