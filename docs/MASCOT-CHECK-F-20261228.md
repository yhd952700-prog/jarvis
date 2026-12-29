# MASCOT-CHECK-F 2026-12-28

范围：吉祥物残留新形状。mascot 首批/b/c/d/e、avatar a–g
已判定面未重做，探针只临时目录先实证全中。判定仍归
唯一权威 `src/common/mascot_value.py`，不另立副本。
24 家嘲讽常开到变态真狠，本批还账点：事件类型换个
实体拼写就绕判、影子键藏真协作者、垃圾前缀藏真 id。

## 真缺陷与修复

1. **事件类型实体/注入/边缘照骑**：`alice&ampbob`/
   `alice&copybob`/`alice;bob`/`alice|bob`/`.alice`/
   `[alice]`/`alice..bob` 照作事件类型（identity=False
   跳过整块 g 判定）。现形状/实体/注入/边缘同判，
   保留命名空间/Windows 别名仍只判身份；
   `session.open`/`user.cancel`/`bot.status` 保留。
2. **payload filler 与不安全整数**：填充字形字符串
   （U+2800/U+3164/U+FFFC）照骑 payload/detail 未知值，
   id/detail 早已拒绝；`9007199254740993` 照骑 journal、
   sidecar 读回另一个数。现 filler 拒绝，整数只认
   JS 安全范围 ±(2^53-1)。
3. **activity 影子键藏真字段**：`Collaborators`/
   全角键读空协作者/task/step，`Type` 读无活动。
   现已知键 NFKC+casefold 规范（detail 同口径），
   重复折叠键 fail-closed 不挑拼写。
4. **垃圾前缀藏真 id**：10001 条 `bad;N` 吃光
   collaborators 判定预算、200001 条 `bad|N` 吃光
   seen 预算，真 id 被藏。现注入/实体/编码/控制/
   filler 等确定拒绝形状廉价预筛不吃预算。

## 验证

守卫 `tests/test_mascot_check_f_20261228.py` 先红 4 后绿 4。
窄回归 mascot b–f + avatar c–g + event-type ci37
76 passed / 8 errors（`--noconftest` 高载标注；8 errors
为 mascot-b fixture 缺 bounded_duration 基线，avatar-g
同，终态以 CI 为准）；ruff F,E9 净；premerge 脚本不在
稀疏树未跑如实；tests 零删除。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）；判定形状垃圾（同形字/secret
形 id）仍吃判定预算，fail-closed 有界。部署注意：
实体/注入事件类型、filler payload、超安全整数、
重复折叠 activity 键今后拒绝。
未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、
真账号。
