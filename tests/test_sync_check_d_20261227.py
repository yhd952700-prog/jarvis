"""sync-check 续批 d 守卫：exact/secret/无界残留（探针实证）。"""

from src.common import sync_value as sv

SECRET = "sk-" + "A" * 40


class EvilStr(str):
    def strip(self, *a, **k):
        return SECRET


class EvilDict(dict):
    def items(self):
        return [("password", SECRET)]


class EvilList(list):
    def __iter__(self):
        return iter([{"node_id": SECRET}] * 3)

    def __len__(self):
        return 1


def test_exact_hooks_never_run():
    assert sv.label_or_none(EvilStr("ok")) is None
    assert sv.label_or_none(SECRET) is None
    assert sv.scrub_credentials(EvilDict(name="x")) is None
    assert sv.peer_rows(EvilList()) == []
    assert sv.count_of(EvilList([1, 2, 3])) == 0
    assert sv.clean_turns(EvilList()) == []
    assert sv.payload_or_none(EvilDict()) is None
    assert sv.entity_shape_ok({"kind": EvilStr("k"), "id": "i",
                               "sha256": "a" * 64, "payload": {}}) is False


def test_scrub_secret_values_and_camel_keys():
    out = sv.scrub_credentials({
        "name": "x", "note": SECRET, "privateKey": "plainvalue123",
        "api_key_ref": SECRET, "vault_ref": "v1",
        "nested": [{"note": SECRET, "keep": 1}]})
    assert out == {"name": "x", "vault_ref": "v1",
                   "nested": [{"keep": 1}]}


def test_scrub_bounded_dag_and_depth():
    dag = {"a": 1}
    for _ in range(25):
        dag = {"x": dag, "y": dag}
    out = sv.scrub_credentials(dag)
    assert len(str(out)) < 2_000_000
    deep = cur = {}
    for _ in range(200):
        cur["a"] = {}
        cur = cur["a"]
    assert sv.scrub_credentials(deep) is not None  # 截断不崩


def test_conflict_crdt_clock_shapes():
    out = sv.clean_conflict({"kind": "k", "at": float("nan"),
                             "turn": float("inf"), "from_node": SECRET})
    assert out == {"kind": "k"}
    assert sv.clean_crdt_docs({"d": "!!!not b64!!!"}) == {}
    assert sv.clean_crdt_docs({"d": SECRET}) == {}
    assert sv.finite_clock_or_none(10 ** 400) is None
    assert sv.finite_clock_or_none(1.5) == 1.5


def test_envelope_json_entity_shapes():
    assert sv.envelope_parts({"v": 1, "pub": SECRET, "ct": "AAAA"}, 1) is None
    assert sv.envelope_parts({"v": 1, "pub": "cHVia2V5", "ct": "AAAA"}, 1) \
        == ("cHVia2V5", "AAAA")
    assert sv.json_shape_ok({"x": float("nan")}) is False
    assert sv.json_shape_ok({"x": [1, "a", None]}) is True
    deep = cur = []
    for _ in range(500):
        nxt = []
        cur.append(nxt)
        cur = nxt
    assert sv.json_shape_ok(deep) is False
    assert sv.entity_shape_ok({"kind": "k", "id": "i", "sha256": "a" * 64,
                               "payload": {}, "api_key": SECRET}) is False
    assert sv.entity_shape_ok({"kind": "k", "id": "i", "sha256": "a" * 64,
                               "payload": {"name": "x"}}) is True
