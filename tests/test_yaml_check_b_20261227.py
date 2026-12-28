"""yaml-check-b guards: semantic dup keys, plain shapes, exact caps."""
import os
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def test_semantic_duplicate_and_merge_keys_rejected():
    from src.common.yaml_value import parse_yaml_mapping
    assert parse_yaml_mapping("a: 1\nb: [true, 1.5, null, x]\n") == {
        "a": 1, "b": [True, 1.5, None, "x"]}
    for doc in ("on: 1\nyes: 2\n", "true: 1\non: 2\n", "1: a\n0x1: b\n",
                "1: a\ntrue: b\n", "~: a\nnull: b\n", "1.0: a\n1.00: b\n",
                "123: a\n", "true: a\n", "a: 1\n<<:\n  b: 2\n",
                "<<: {x: 1}\n", "a:\n  x: 1\n  <<: {x: 2}\n"):
        with pytest.raises(ValueError):
            parse_yaml_mapping(doc)


def test_nonplain_tags_and_nonfinite_rejected():
    from src.common.yaml_value import parse_yaml_mapping
    for doc in ("d: 2026-01-01\n", "d: !!binary aGk=\n",
                "d: !!set {a: null}\n", "d: !!omap [{a: 1}]\n",
                "a: .nan\n", "a: .inf\n", "a: -.inf\n",
                "a: " + "9" * 5000 + "\n", "a: " + "9" * 100 + "\n"):
        with pytest.raises(ValueError):
            parse_yaml_mapping(doc)


def test_exact_inputs_caps_and_environment():
    from src.common.yaml_value import environment_name, parse_yaml_mapping

    class EvilStr(str):
        def strip(self, *a):
            return "production"

        def lower(self):
            return "production"

    class EvilInt(int):
        def __gt__(self, other):
            return False

    assert environment_name(EvilStr("../../evil")) == "development"
    assert environment_name("!!", default="../../evil") == "development"
    assert environment_name(None, default="staging") == "staging"
    assert environment_name(" " * 5000 + "prod") == "development"
    assert environment_name(" Production ") == "production"
    with pytest.raises(ValueError):
        parse_yaml_mapping(EvilStr("a: 1"))
    with pytest.raises(ValueError):
        parse_yaml_mapping("a: \ud800x")
    with pytest.raises(ValueError):
        parse_yaml_mapping("a: " + "x" * 5000, max_bytes=EvilInt(10))
    with pytest.raises(ValueError):
        parse_yaml_mapping("a: 1", max_bytes=True)
    with pytest.raises(ValueError):
        parse_yaml_mapping("a: 1", max_bytes=10 ** 18)
    with pytest.raises(ValueError):
        parse_yaml_mapping("a: 1", max_bytes=0)


def test_secret_bidi_keys_rejected():
    from src.common.yaml_value import parse_yaml_mapping
    assert parse_yaml_mapping("api_key: x\n/v1/chat: {}\n") == {
        "api_key": "x", "/v1/chat": {}}
    for doc in ("sk-1234567890abcdefghij: 1\n", "a\u202eb: 1\n",
                "a\ud800b: 1\n"):
        with pytest.raises(ValueError):
            parse_yaml_mapping(doc)


def test_read_bounded_symlink_and_evil_path(tmp_path):
    from src.common.yaml_value import read_yaml_mapping, read_yaml_text_bounded
    target = tmp_path / "victim.yaml"
    target.write_text("secret: hunter2\n", encoding="utf-8")
    link = tmp_path / "config.yaml"
    os.symlink(target, link)
    assert read_yaml_mapping(link) == {}
    assert read_yaml_mapping(target) == {"secret": "hunter2"}

    class EvilPath:
        def __fspath__(self):
            return str(target)

    assert read_yaml_mapping(EvilPath()) == {}

    class EvilInt(int):
        def __gt__(self, other):
            return False

    assert read_yaml_text_bounded(target, max_bytes=EvilInt(1)) is None
    assert read_yaml_text_bounded(target, max_bytes=True) is None
    real = tmp_path / "real"
    real.mkdir()
    (real / "c.yaml").write_text("a: 1\n", encoding="utf-8")
    os.symlink(real, tmp_path / "linkdir")
    assert read_yaml_mapping(tmp_path / "linkdir" / "c.yaml") == {}
