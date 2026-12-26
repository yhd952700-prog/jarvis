"""Upload cap sweep batch 2: tus PATCH must stream with a remaining cap.

Batch 1 capped every UploadFile read in gateway/api. The remaining raw
upload surface was tus PATCH ``body: bytes = Body(b"")``: FastAPI read the
whole chunk into memory (middleware upload tier allows 50 MiB) before the
handler checked it against the declared Upload-Length (<=10 MB total).
"""
import asyncio
import inspect
import pathlib

from src.gateway import tus_uploads


class FakeRequest:
    def __init__(self, chunks):
        self._chunks = chunks
        self.consumed = 0

    async def stream(self):
        for chunk in self._chunks:
            self.consumed += 1
            yield chunk


def test_tus_patch_read_stops_at_remaining_cap():
    req = FakeRequest([b"x" * 100, b"y" * 100, b"z" * 100])
    out = asyncio.run(tus_uploads._read_capped_patch(req, 150))
    assert out is None
    # Aborted as soon as the cap was crossed, third chunk never pulled.
    assert req.consumed == 2


def test_tus_patch_read_under_cap_returns_body():
    req = FakeRequest([b"ab", b"cd"])
    out = asyncio.run(tus_uploads._read_capped_patch(req, 4))
    assert out == b"abcd"
    assert req.consumed == 2


def test_tus_patch_no_raw_body_bytes_param():
    params = inspect.signature(tus_uploads.tus_patch).parameters
    assert "body" not in params
    assert inspect.iscoroutinefunction(tus_uploads.tus_patch)


def test_no_raw_body_bytes_upload_in_gateway_or_api():
    root = pathlib.Path(tus_uploads.__file__).resolve().parents[1]
    offenders = []
    for base in (root / "gateway", root / "api"):
        for path in base.rglob("*.py"):
            if "bytes = Body(" in path.read_text(encoding="utf-8"):
                offenders.append(str(path.relative_to(root)))
    assert offenders == []
