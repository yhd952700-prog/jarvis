"""ci-cluster shard33: text-tools codec runners must not bypass the
base64 sole authority (encoding-sweep2 red: 6 direct b64decode in
gateway/text_tools_api.py, added after the sweep by codec batches).
"""
import ast
import pathlib

SRC = pathlib.Path(__file__).resolve().parents[1] / "src"


def test_text_tools_no_direct_base64():
    tree = ast.parse(
        (SRC / "gateway" / "text_tools_api.py").read_text(encoding="utf-8"))
    bad = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            bad += [a.name for a in node.names
                    if a.name == "base64" or a.name.startswith("base64.")]
        if isinstance(node, ast.Call):
            func = ast.unparse(node.func)
            if func.startswith("base64."):
                bad.append(f"{func}:{node.lineno}")
    assert bad == []


def test_authority_accepts_wrapped_paste_and_rejects_junk():
    from src.common.base64_codec import b64_decode, b64_encode

    assert b64_encode(b"\x00\xff") == "AP8="
    # pasted wrapped base64 (newlines/spaces) decodes via authority
    assert b64_decode("AP\n8= ") == b"\x00\xff"
    for junk in ("AP8=!!!", "AP8=\u00a0", "-_8="):
        try:
            b64_decode(junk)
        except ValueError:
            pass
        else:
            raise AssertionError(f"junk accepted: {junk!r}")
