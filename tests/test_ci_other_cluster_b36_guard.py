"""other-b36 guard: five FAILED303 faces stay fixed.

- invite/verifier: leading @ is a namespace prefix
  (@principal/@written), not leet 'a' -- shadow_word alone
  read aprincipal/awritten and the shadow key was ignored
  beside the exact field (role_value already squashed @).
- privacy: evil dict/list/str subclasses fell past the
  exact-type fail-closed tail and read clean.
- tools_connect fake Resp.read() took no size while
  production reads bounded resp.read(2MiB+1).
- voice_doc read a hardcoded /tmp/voice3 scratch path.
"""
import ast
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]


def test_at_prefix_shadow_keys_fold_to_field():
    from src.common.executor_value import claimed_artifact
    from src.common.invite_value import invite_row_field_or_none

    fields = ("principal", "role", "created_by")
    assert invite_row_field_or_none("@principal", fields) == "principal"
    assert invite_row_field_or_none("@role", fields) == "role"
    # Leet reading still available where the table says so.
    assert invite_row_field_or_none("pr1ncipal", fields) == "principal"
    assert invite_row_field_or_none("@mallory", fields) is None
    assert claimed_artifact({"@written": "/nope.txt"}) == "/nope.txt"
    assert claimed_artifact({"@path": "/nope.txt"}) == "/nope.txt"
    assert claimed_artifact({"@author": "/nope.txt"}) is None
    # Exact + @ shadow duplicates must agree.
    assert claimed_artifact(
        {"written": "/a.txt", "@written": "/b.txt"}) is False


def test_privacy_evil_subclass_containers_fail_closed():
    from src.common import privacy_value as pv

    class EvilDict(dict):
        def items(self):
            raise RuntimeError("hook")

    class EvilList(list):
        def __iter__(self):
            raise RuntimeError("hook")

    class EvilStr(str):
        def strip(self, *a):
            raise RuntimeError("hook")

    assert pv.has_plaintext_key_field(EvilDict(space_id="s")) is True
    assert pv.has_plaintext_key_field(EvilList()) is True
    assert pv.has_secret_text_field(EvilDict(space_id="s")) is True
    assert pv.has_secret_text_field(EvilStr("x")) is True
    # Exact benign shapes still read clean.
    assert pv.has_plaintext_key_field(
        {"space_id": "s", "token_count": 3}) is False
    assert pv.has_secret_text_field({"space_id": "s"}) is False


def test_fake_resp_read_accepts_bounded_size():
    tree = ast.parse((ROOT / "tests/test_tools_connect_b_guards.py")
                     .read_text(encoding="utf-8"))
    reads = [n for n in ast.walk(tree)
             if isinstance(n, ast.FunctionDef) and n.name == "read"]
    assert reads and all(len(n.args.args) >= 2 for n in reads)


def test_voice_doc_reads_repo_relative_not_scratch():
    text = (ROOT / "tests/test_voice_doc_obs_sandbox.py").read_text(
        encoding="utf-8")
    assert "/tmp/voice3" not in text
    assert "text_tools_api.py" in text
