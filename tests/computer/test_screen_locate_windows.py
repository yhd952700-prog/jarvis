"""屏幕定位面（第一梯队 D）：uiautomation 控件 -> 边界/中心点/按标识定位。

纯函数层单测（假控件对象），不依赖真 Windows；真机读面仍 REAL-MACHINE
PENDING。隐私口径：定位记录绝不含 Name/Value 文本。
"""

from __future__ import annotations

from types import SimpleNamespace

from src.computer.backends.windows import (
    element_locator,
    foreground_elements_payload,
    locate_element,
)


def _rect(left, top, right, bottom):
    return SimpleNamespace(left=left, top=top, right=right, bottom=bottom)


def _child(control_type="ButtonControl", automation_id="", rect=None,
           offscreen=False, name="秘密文本", value="用户输入"):
    return SimpleNamespace(
        ControlTypeName=control_type,
        AutomationId=automation_id,
        BoundingRectangle=rect,
        IsOffscreen=offscreen,
        Name=name,
        Value=value,
    )


def test_element_locator_center_and_no_text():
    element = element_locator(
        _child(automation_id="saveBtn", rect=_rect(100, 200, 300, 260)), 3)
    assert element == {
        "index": 3,
        "control_type": "ButtonControl",
        "automation_id": "saveBtn",
        "bounds": {"left": 100, "top": 200, "right": 300, "bottom": 260},
        "center": {"x": 200, "y": 230},
        "offscreen": False,
    }
    assert "秘密文本" not in str(element)
    assert "用户输入" not in str(element)


def test_element_locator_invalid_rect_has_no_center():
    for rect in (None, _rect(10, 10, 10, 50), _rect(50, 50, 10, 90)):
        element = element_locator(_child(rect=rect), 0)
        assert element["bounds"] is None
        assert element["center"] is None


def test_foreground_payload_counts_types_and_truncation():
    children = [
        _child("ButtonControl", "a", _rect(0, 0, 10, 10)),
        _child("EditControl", "b", _rect(20, 0, 60, 10)),
        None,
    ]
    control = SimpleNamespace(GetChildren=lambda: children)
    payload = foreground_elements_payload(control)
    assert payload["supported"] is True
    assert payload["count"] == 2
    assert payload["control_types"] == ["ButtonControl", "EditControl"]
    assert payload["truncated"] is False
    assert [e["automation_id"] for e in payload["elements"]] == ["a", "b"]


def test_locate_by_automation_id_skips_offscreen_and_centerless():
    elements = [
        element_locator(_child(automation_id="x", rect=_rect(0, 0, 10, 10),
                               offscreen=True), 0),
        element_locator(_child(automation_id="x", rect=None), 1),
        element_locator(_child(automation_id="x", rect=_rect(100, 100, 200, 160)), 2),
        element_locator(_child(automation_id="y", rect=_rect(0, 0, 10, 10)), 3),
    ]
    hit = locate_element(elements, automation_id="x")
    assert hit is not None and hit["index"] == 2
    assert hit["center"] == {"x": 150, "y": 130}
    assert locate_element(elements, automation_id="missing") is None
    assert locate_element(elements, control_type="EditControl") is None
    by_index = locate_element(elements, index=3)
    assert by_index is not None and by_index["automation_id"] == "y"
    assert locate_element([], automation_id="x") is None
    assert locate_element(None) is None
