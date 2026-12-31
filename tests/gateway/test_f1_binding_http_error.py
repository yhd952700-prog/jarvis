"""F1 桌面逐按钮审计：模型绑定失效聊天面不得 500。

实点复现：供应商缺 Base URL 时 POST /v1/chat/stream 抛
BindingInvalidError 未映射，网关通用 500「意外问题」。
修复：_binding_http_error 映射 409 + 诚实原因（不静默换模型）。
"""
from src.gateway.chat import _binding_http_error
from src.model_hub.service import BindingInvalidError


def test_binding_invalid_maps_to_409_with_reason():
    exc = BindingInvalidError(
        "供应商连接失败: 审计本地模型（invalid_config: 缺少 Base URL。）",
        code="invalid_config",
    )
    mapped = _binding_http_error(exc)
    assert mapped is not None
    assert mapped.status_code == 409
    assert mapped.detail["code"] == "invalid_config"
    assert "缺少 Base URL" in mapped.detail["message"]


def test_other_exceptions_not_mapped():
    assert _binding_http_error(RuntimeError("boom")) is None
    assert _binding_http_error(ValueError("x")) is None
