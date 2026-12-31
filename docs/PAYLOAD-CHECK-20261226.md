# PAYLOAD-CHECK 20261226
唯一判定 `src/common/payload_value.py`，闸口 `src/common/input_guard.py`。
修复：scan 非文本/不平衡闭合 IndexError→JsonShapeError；ensure NaN/Inf 与非文本键碰撞照收→严格 JSON；C1/双向控制字符漏放；非文本/垃圾界限崩面；trim 回显 token/approval_id 泄密与容器键 repr；字段标签容器 repr；value_error 原文密钥泄漏；名称/说明容器 str() repr 照存；space_id 控制字符照收。
守卫 tests/test_payload_check_guard.py 6 passed（--noconftest 高载，终态 CI）。
残留：存量坏行不回写（删数据待 Hughes 批）；总元素数仍按单容器上限口径。
未验：CI 终态、全量 conftest、常驻旧树。
