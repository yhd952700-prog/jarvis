"""Second/third-arg Any faces: evil subclass hooks fail closed.

Probe (cluster14): src/common 2-3 param public faces, evil
str/dict/list/int/bytes subclass in arg2/3. Any/unannotated
faces crashed on eq/repr/hash/len hooks; typed str label
faces are caller-guaranteed and untouched.
"""
import pytest


class EvilStr(str):
    def __bool__(self):
        raise RuntimeError("evil-bool")

    def __eq__(self, other):
        raise RuntimeError("evil-eq")

    def __hash__(self):
        raise RuntimeError("evil-hash")

    def __repr__(self):
        raise RuntimeError("evil-repr")

    __str__ = __repr__

    def __len__(self):
        raise RuntimeError("evil-len")


def test_evil_second_arg_fail_closed():
    from src.common.batch_result import batch_error_parts
    from src.common.browser_value import judged_browser_task_outcome
    from src.common.chunking_value import chunking_error_parts
    from src.common.chinese_numerals import arabic_to_chinese
    from src.common.cosine import cosine_similarity_batch
    from src.common.dependency_value import dependency_error_parts
    from src.common.github_value import names
    from src.common.image_value import image_error_parts
    from src.common.login_value import login_event_or_empty
    from src.common.media_value import media_error_parts
    from src.common.probe_value import probe_error_parts
    from src.common.rbac_value import abac_compare, condition_holds
    from src.common.rea_status import rea_boundary_check
    from src.common.salesforce_value import sf_post_payload_or_raise
    from src.common.skill_value import skill_error_parts
    from src.common.windows_value import bgra_shape

    evil = EvilStr("x")
    for parts in (batch_error_parts, chunking_error_parts,
                  dependency_error_parts, image_error_parts,
                  media_error_parts, probe_error_parts,
                  skill_error_parts):
        out = parts(None, evil)
        assert isinstance(out, dict)
        assert "EvilStr" in out["message"] or out["message"]
    assert judged_browser_task_outcome(None, None, evil) is None
    assert arabic_to_chinese(123, evil) is None
    assert cosine_similarity_batch([1.0], evil) == []
    assert names({"k": []}, evil, "f") == []
    assert names({"k": []}, "k", evil) == []
    event = login_event_or_empty("alice", evil, "tok")
    assert event["principal"] == "" and event["secret"] == ""
    assert abac_compare(1, evil, 1) is False
    assert condition_holds(1, evil, 1) is False
    assert condition_holds(1, "eq", evil) is False
    verdict = rea_boundary_check(evil, evil, True)
    assert verdict["allowed"] is False
    assert verdict["ownership"] is None and verdict["purpose"] is None
    with pytest.raises(ValueError):
        sf_post_payload_or_raise("x", "hi", evil)
    with pytest.raises(ValueError):
        bgra_shape(b"\x00" * 4, evil, 1)
    with pytest.raises(ValueError):
        bgra_shape(b"\x00" * 4, 1, evil)


def test_benign_second_arg_kept():
    from src.common.batch_result import batch_error_parts
    from src.common.browser_value import judged_browser_task_outcome
    from src.common.chinese_numerals import arabic_to_chinese
    from src.common.cosine import cosine_similarity_batch
    from src.common.github_value import names
    from src.common.login_value import login_event_or_empty
    from src.common.rbac_value import condition_holds
    from src.common.windows_value import bgra_shape

    assert isinstance(batch_error_parts(None, "batch"), dict)
    assert judged_browser_task_outcome(None, (), "passed") == "validated"
    # cn2an is a declared dependency: where installed (CI) valid
    # mode converts exactly; absent (scratch venv) it reads None.
    # Evil mode reads None either way (asserted above).
    import importlib.util
    if importlib.util.find_spec("cn2an") is not None:
        assert arabic_to_chinese(123, "low") == "一百二十三"
    else:
        assert arabic_to_chinese(123, "low") is None
    rows = cosine_similarity_batch([1.0, 0.0], [[1.0, 0.0], [0.0, 1.0]])
    assert rows[0] > 0.99 and abs(rows[1]) < 0.01
    assert names({"k": [{"f": "a"}]}, "k", "f") == ["a"]
    event = login_event_or_empty("", "", "tok")
    assert event["token"] == "tok"
    assert condition_holds(1, "eq", 1) is True
    data, w, h = bgra_shape(b"\x00" * 4, 1, 1)
    assert (w, h) == (1, 1) and len(data) == 4
