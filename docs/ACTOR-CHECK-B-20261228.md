# ACTOR-CHECK-B 2026-12-28

范围：actor 残留新形状；首批 20261227（protected fake-human、world exact、
gate identity、usage grouping garbage）已判定面未重做。判定归唯一权威
`src/common/actor_value.py`（形状委托 principal、拆分 secret 委托 grant、
identity text 委托 identity_value）。24 家嘲讽常开到变态真狠。

## 真缺陷与修复
1. **metadata 自称 human 写穿保护路径**：FilesystemAdapter 读请求
   metadata actor，`human`/全角/`human:human` 绕 protected-path 拦截真写
   程序本体。现只认构造时信任 actor（默认 autonomous），
   WorldInterface 接线同步界面 actor，metadata 自称不算。
2. **篡改 _actor 读 human**：影子/垃圾/None/数字 _actor 让 autonomous
   界面读 default-allow。现每面重判定，垃圾 fail-closed autonomous。
3. **evil str world actor**：`__eq__` 全 True 子类冒充。现 exact 类型。
4. **identity text secret/bidi**：原文/拆分/编码 secret 与 bidi 照骑
   usage grouping，evil strip 造假。现 exact+委托判定读空，全角折叠一身份。
5. **judged actor 形状**：边缘/穿越/实体/编码/$设备/命名空间/包裹保留
   第二 actor。现 principal 形状权威拒绝，secret actor 拒绝。
6. **shell gate 影子 autonomous**：填充/大小写/全角拼写绕显式 policy
   要求口径。现影子折叠同判，垃圾 actor 非 shell 面默认拒绝。

## 验证
守卫 `tests/test_actor_check_b_20261228.py` 先红 5 后绿 6；首批+续批
10 passed；world actor wiring/autonomous/usage grouping 1967 passed
（`--noconftest` 高载标注，终态以 CI 为准）；ruff F,E9 见 journal。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）。
部署注意：FilesystemAdapter 默认 autonomous，人工面须构造
`actor="human"` 或经 human WorldInterface；请求 metadata actor
不再决定保护路径放行。如实未验：CI 终态、全量 conftest、常驻旧树、
Windows 真机、真账号。
