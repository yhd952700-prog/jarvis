from src.common import shell_value as s

SECRET = "sk-live-SECRETVALUE123"


class EvilStr(str):
    def strip(self, *a):
        return "human"

    def lower(self):
        return "human"

    def casefold(self):
        return "human"


def test_evil_subclasses_never_run_hooks():
    assert s.actor_or_none(EvilStr(SECRET)) is None
    assert s.is_human_actor(EvilStr(SECRET)) is False
    assert s.program_or_none(EvilStr(SECRET)) is None

    class EvilList(list):
        def __iter__(self):
            return iter(["bash"])

        def __len__(self):
            return 1

    assert s.string_list_or_none(EvilList(["x"])) is None
    assert s.capabilities_or_none(EvilList(["x"])) is None
    assert s.forbidden_arg_hit(EvilList(["rm"]), ["-rf"]) is True

    class EvilDict(dict):
        def items(self):
            return [("safe", 1)]

    assert s.metadata_or_none(EvilDict({"password": SECRET})) is None
    assert s.request_fields_or_none(EvilDict()) is None

    class EvilFloat(float):
        def __float__(self):
            return 1.0

    assert s.max_seconds_or_none(EvilFloat(float("inf"))) is None
    assert s.description_or_none(EvilStr("x")) is None
    assert s.cwd_roots_or_none([EvilStr("/")]) is None


def test_metadata_bounded_secret_and_depth():
    assert s.metadata_or_none({"note": SECRET}) == {}
    assert s.metadata_or_none({"x": ["a" * 1000] * 10000}) is None
    deep = cur = {}
    for _ in range(100):
        cur["a"] = {}
        cur = cur["a"]
    assert s.metadata_or_none(deep) is None
    assert s.metadata_or_none({"ok": ["a", 1, True, None]}) == {
        "ok": ["a", 1, True, None]}


def test_sandbox_property_hook_never_runs():
    class Evil:
        @property
        def network(self):
            raise RuntimeError(SECRET)

    cleaned = s.sandbox_dict_clean(Evil())
    assert cleaned["network"] is False


def test_normal_shapes_still_pass():
    assert s.actor_or_none("human") == "human"
    assert s.is_human_actor("human") is True
    assert s.program_or_none("bash") == "bash"
    assert s.string_list_or_none(["a", "b"]) == ["a", "b"]
    assert s.max_seconds_or_none(5) == 5.0
    assert s.forbidden_arg_hit(["rm", "-rf"], ["-rf"]) is True
    assert s.forbidden_arg_hit(["ls"], ["-rf"]) is False
