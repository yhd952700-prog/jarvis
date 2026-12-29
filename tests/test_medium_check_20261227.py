"""medium-check 20261227: Medium residual shapes fail-closed.

Fake _api_call only; nothing is really published/uploaded.
"""
import pytest

from src.integrations.base_adapter import AuthType, IntegrationConfig
from src.integrations.medium_adapter import (
    MediumAdapter, MediumPost, MediumUploadedImage, MediumUser,
)


def _adapter():
    cfg = IntegrationConfig(
        name="m", base_url="https://api.medium.com/v1",
        auth_type=AuthType.BEARER_TOKEN, access_token="tok")
    a = MediumAdapter(cfg)
    a.calls = []
    a._api_call = lambda p, **k: (a.calls.append(p),
                                  {"data": {"id": "p1", "title": "t",
                                            "username": "bob"}})[1]
    return a


def _raw(name):
    fn = MediumAdapter.__dict__[name]
    return getattr(fn, "__wrapped__", fn)


def test_entry_ids_judged_never_container_repr_into_path():
    a = _adapter()
    for fn in (lambda: a.get_user_by_username({"api_key": "SECRET"}),
               lambda: a.get_user_by_username("a b"),
               lambda: a.list_user_publications({"api_key": "SECRET"}),
               lambda: a.get_publication(["x"]),
               lambda: a.list_publication_contributors(None),
               lambda: a.get_post(["x"]),
               lambda: a.get_post({"api_key": "SECRET"}),
               lambda: _raw("create_post")(
                   a, MediumPost(title="t", content="c"),
                   user_id={"api_key": "SECRET"}),
               lambda: _raw("create_post_in_publication")(
                   a, MediumPost(title="t", content="c"),
                   publication_id="..")):
        with pytest.raises(Exception) as ei:
            fn()
        assert "SECRET" not in str(ei.value)
    assert a.calls == []
    assert a.get_post("p1").id == "p1"
    assert a.get_user_by_username("bob").username == "bob"


def test_format_helpers_and_uploaded_image_judged():
    with pytest.raises(ValueError):
        MediumAdapter.format_markdown_post({"api_key": "S"}, "b")
    with pytest.raises(ValueError):
        MediumAdapter.format_html_post("t", ["b"])
    with pytest.raises(ValueError):
        MediumAdapter.format_markdown_post("t", "b", tags="abc")
    p = MediumAdapter.format_markdown_post("t", "b", tags=["x", "x"])
    assert p.tags == ["x"]
    assert MediumUploadedImage(url="javascript:alert(1)").url == ""
    assert MediumUploadedImage(url="data:text/html,x").url == ""

    class Evil(str):
        def strip(self, *a):
            raise RuntimeError("SECRET")
    assert MediumUploadedImage(url=Evil("https://x/y.png")).url == ""
    assert MediumUploadedImage(
        url="https://x/y.png", md5="A" * 32).url == "https://x/y.png"


def test_upload_shapes_rejected_before_network(tmp_path):
    a = _adapter()
    for data, ctype in (({"api_key": "S"}, "image/png"),
                        ("hello", "image/png"), (b"", "image/png"),
                        (b"x" * (10 * 1024 * 1024 + 1), "image/png"),
                        (b"x", "image/png\r\nX-Evil: 1"),
                        (b"x", "text/html"), (b"x", ["image/png"])):
        with pytest.raises(ValueError) as ei:
            _raw("upload_image")(a, data, ctype)
        assert "SECRET" not in str(ei.value)
    with pytest.raises(ValueError):
        _raw("upload_image_from_file")(a, {"api_key": "S"})
    big = tmp_path / "big.png"
    big.write_bytes(b"x" * (10 * 1024 * 1024 + 1))
    with pytest.raises(ValueError):
        _raw("upload_image_from_file")(a, str(big))


def test_status_repr_cache_tamper_never_crashes_or_fake():
    a = _adapter()
    a._user = {"username": "SECRET"}
    a._publications = "abc"
    a._cached_posts = ["x"]
    st = a.get_status()
    assert "SECRET" not in repr(st.extra)
    assert "SECRET" not in repr(a)
    a._user = MediumUser(id="u1", username="bob", name="Bob")
    a._publications = []
    from src.integrations.base_adapter import BoundedTtlDict
    a._cached_posts = BoundedTtlDict()
    a._api_call = lambda p, **k: {"data": {}}
    # medium-check-b: 空应答假成功改抛错，空 id 不进缓存。
    with pytest.raises(Exception):
        _raw("create_post")(a, MediumPost(title="t", content="c"))
    assert "" not in a._cached_posts
