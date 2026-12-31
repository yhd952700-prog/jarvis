"""ci-other-cluster-a31: encoding-sweep2 residuals closed.

CI 52920303145: test_no_direct_b64decode_outside_authority failed on
4 text_tools_api sites (pe/font/audio-tag/doc-to-markdown entries
decoded caller base64 directly instead of the base64_codec sole
authority); the same direct form later landed in redaction/leak_scan
encoded-token decoding (cluster37). test_no_subprocess_text_mode_
without_encoding failed on hyperframes_status (locale-dependent
decode of validator output). All decode faces now route through the
authority / pin utf-8.
"""
import ast
import binascii
import pathlib
import re

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
FILES = [
    "gateway/text_tools_api.py",
    "common/redaction.py",
    "common/leak_scan.py",
]


def test_no_direct_b64decode_in_routed_files():
    for rel in FILES:
        tree = ast.parse((SRC / rel).read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Call):
                func = ast.unparse(node.func)
                assert not re.search(
                    r"(^|\.)(b64decode|urlsafe_b64decode)$", func
                ), f"{rel}:{node.lineno} {func}"


def test_hyperframes_subprocess_pins_utf8():
    tree = ast.parse(
        (SRC / "common/hyperframes_status.py").read_text(encoding="utf-8"))
    found = 0
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and ast.unparse(node.func).endswith("run"):
            kw = {k.arg: k.value for k in node.keywords if k.arg}
            if isinstance(kw.get("text"), ast.Constant) and kw["text"].value:
                found += 1
                assert isinstance(kw.get("encoding"), ast.Constant)
                assert kw["encoding"].value == "utf-8"
    assert found == 1


def test_authority_strictness_preserved():
    from src.common.base64_codec import b64_decode

    assert b64_decode("aGVsbG8=") == b"hello"
    with pytest.raises(binascii.Error):
        b64_decode("aGVsbG8=!!!")
