"""gdrive-check 守卫：云盘只读面形状判定（离线 mock）。"""
import httpx
import pytest

from src.integrations.google_drive import (
    DriveClient, DriveNotConfiguredError, drive_status)

READONLY = "https://www.googleapis.com/auth/drive.readonly"


def _client(payload=None, text=None, calls=None):
    def handler(request):
        if calls is not None:
            calls.append(str(request.url))
        if text is not None and "alt=media" in str(request.url):
            return httpx.Response(200, text=text)
        return httpx.Response(200, json=payload)
    return DriveClient("tok", transport=httpx.MockTransport(handler))


def test_token_shape_rejected():
    for bad in (123, ["t"], "a\r\nX-Evil: 1", "a b", "", None):
        with pytest.raises(DriveNotConfiguredError):
            DriveClient(bad)


def test_list_write_shape_zero_call():
    calls = []
    client = _client({"files": []}, calls=calls)
    for kwargs in ({"page_size": "x"}, {"page_size": True},
                   {"page_size": 1.5}, {"query": ["a"]},
                   {"query": {"q": 1}}, {"query": "a\x00b"}):
        with pytest.raises(ValueError):
            client.list_files(**kwargs)
    assert calls == []
    assert client.list_files(page_size=999) == []
    assert "pageSize=100" in calls[-1]


def test_list_read_cleaning():
    payload = {"files": [
        "bad-row",
        {"name": "no-id"},
        {"id": ["a"], "name": {"b": 1}, "mimeType": ["text/plain"],
         "size": "9" * 30, "modifiedTime": ["t"]},
        {"id": "f1", "name": "a.txt", "mimeType": "text/plain",
         "size": "12", "modifiedTime": "2026-12-17T00:00:00Z"},
        {"id": "f2", "name": "b", "mimeType": "text/plain",
         "size": -3, "modifiedTime": "t"},
    ]}
    files = _client(payload).list_files()
    assert [f["id"] for f in files] == ["f1", "f2"]
    assert files[0]["size"] == 12 and files[1]["size"] is None
    assert _client([1]).list_files() == []
    assert _client({"files": {"a": 1}}).list_files() == []


def test_get_file_shape_and_read_cleaning():
    calls = []
    client = _client({"name": "x"}, calls=calls)
    for bad in ("", "  ", ["f1"], None, "a/b", "a b"):
        with pytest.raises(ValueError):
            client.get_file(bad)
    assert calls == []
    meta = _client({"id": ["f1"], "name": {"n": 1},
                    "mimeType": ["text/plain"], "size": True}
                   ).get_file("f1")
    assert meta == {"id": "f1", "name": "", "mime_type": "",
                    "size": None, "modified_time": ""}
    with pytest.raises(ValueError):
        _client([1]).get_file("f1")


def test_read_text_max_chars_shape():
    payload = {"id": "f1", "name": "a.txt", "mimeType": "text/plain"}
    client = _client(payload, text="hello world")
    for bad in (-1, "x", True, 1.5):
        with pytest.raises(ValueError):
            client.read_text("f1", max_chars=bad)
    out = client.read_text("f1", max_chars=5)
    assert out["text"] == "hello" and out["chars"] == 5
    assert out["truncated"] is True


class _Center:
    def __init__(self, entry):
        self._entry = entry

    def get(self, *args, **kwargs):
        return self._entry


def test_drive_status_cleaning():
    assert drive_status(_Center(["x"]))["connected"] is False
    out = drive_status(_Center({
        "status": "connected", "scopes": READONLY + ".evil",
        "visible_bots": "bot1"}))
    assert out["scopes"] == [] and out["readonly"] is False
    assert out["visible_bots"] == []
    out = drive_status(_Center({
        "status": ["connected"], "scopes": [123, READONLY, READONLY],
        "visible_bots": [["b"], "bot1", "bot1"]}))
    assert out["connected"] is False
    assert out["status"] == "not_connected"
    assert out["scopes"] == [READONLY] and out["readonly"] is True
    assert out["visible_bots"] == ["bot1"]
