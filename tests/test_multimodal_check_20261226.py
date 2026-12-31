"""multimodal-check guards: content-parts text extraction shapes."""
import pytest
from src.ai.providers import (
    AnthropicProvider, _coerce_content_text, _extract_openai_payload_text,
    _require_nonempty_text,
)
from error_types import ProviderEmptyResponseError


class Boom:
    @property
    def text(self):
        raise RuntimeError("boom")


class Eq:
    def __eq__(self, other):
        raise RuntimeError("eqboom")
    __hash__ = object.__hash__


def test_only_text_parts_count():
    parts = [
        {"type": "image_url", "text": "IMG"},
        {"type": "thinking", "text": "THINK"},
        {"type": "tool_use", "text": "TOOL"},
        {"type": "output_text", "text": "out"},
        {"type": " TEXT ", "text": "hi"},
        {"text": "bare"},
        "plain",
    ]
    assert _coerce_content_text(parts) == "outhibareplain"


def test_container_content_never_repr():
    assert _coerce_content_text({"type": "text", "text": "hi", "token": "sk-x"}) == "hi"
    assert _coerce_content_text({"type": "image", "text": "IMG"}) == ""
    assert _coerce_content_text(123) == ""
    assert _coerce_content_text(True) == ""
    assert _coerce_content_text([{"type": Eq(), "text": "hi"}, Boom(),
                                 {"type": "text", "text": ["x"]}]) == ""


def test_anthropic_only_text_blocks():
    p = AnthropicProvider.__new__(AnthropicProvider)
    body = {"content": [
        {"type": "server_tool_use", "text": "TOOL"},
        {"type": "redacted_thinking", "text": "REDACT"},
        {"type": "image", "text": "IMG"},
        {"type": Eq(), "text": "EQ"},
        Boom(),
        "plain",
        {"type": "text", "text": "hi"},
    ]}
    assert p._response_text(body) == "plainhi"
    assert p._response_text({"content": "hello"}) == "hello"


def test_payload_object_shapes_no_crash():
    class Msg:
        content = [{"type": "text", "text": "hi"}]
    class Choice:
        message = Msg()
    assert _extract_openai_payload_text({"choices": (Choice(),)}) == "hi"
    class BoomMsg:
        @property
        def content(self):
            raise RuntimeError("boom")
    assert _extract_openai_payload_text(
        {"choices": [{"message": BoomMsg()}]}) == ""


def test_require_nonempty_only_real_text():
    assert _require_nonempty_text("G", " hi ") == " hi "
    for bad in (None, "", "  ", 123, True, ["hi"], {"x": 1}):
        with pytest.raises(ProviderEmptyResponseError):
            _require_nonempty_text("G", bad)
