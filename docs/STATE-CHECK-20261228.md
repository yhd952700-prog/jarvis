# STATE-CHECK 20261228

自升级状态适配层残留核查。状态机判定唯一权威仍在 TS 核心
`sidecar/src/selfupgrade-state.ts`；形状判定归新唯一权威
`src/common/state_value.py`（secret/文本委托 session_value）。
state-sweep（SkillApproval 转移）、lifecycle a/b/c、sync-check、
tray-check、badge state enum 已判定面未重做。探针只临时目录
假 judge 先实证全中。24 家嘲讽常开到他们嘲我们变态真狠，
本批还账点：垃圾 state.json 能崩 load 或把失败计数清零绕锁死、
secret 能进 state/journal/known-good。

## 真缺陷与修复

1. **垃圾快照崩/绕锁**：非 dict/损坏 JSON `AttributeError`/
   `JSONDecodeError` 崩 load；计数字符串/bool/浮点截断/负数/
   巨数照收（负计数绕锁死门槛）；上限 0；状态容器/secret/
   全角影子照骑。现结构垃圾 fail-closed 可读拒绝
   （`自升级状态文件形状不对`，不回吐内容），计数 exact
   int 有界、上限 ≥1、状态只认大写 token 形状（成员判定
   仍归 TS 核心）。
2. **存量文本/历史骑行**：attempt_id/last_error secret/容器、
   history 字符串逐字拆/secret 条目无界、updated_at 远未来
   照读。现读面清洗：secret/容器读空、历史白名单封顶 50、
   未来时间读空。
3. **detail/reason 落盘**：enter/failure secret/容器 detail
   进 state+journal；unlock 容器 reason `.strip()` 崩、secret
   reason 进 journal；未知状态错误回吐 secret 原文。现 detail/
   reason 清洗后才判定在位，secret/容器读空（unlock 读无理由
   拒绝），未知状态不回吐非 token 原文。
4. **refresh 垃圾磁盘崩**：`int("garbage")` 崩 failure。现同
   快照判定，垃圾 fail-closed，不按陈旧快照继续绕锁。
5. **known-good/journal 白名单**：非 dict known-good 原样返回、
   损坏崩；set_known_good secret/嵌套键进文件+journal；
   journal 任意记录 secret/嵌套照写、整文件读尾行。现
   known-good 白名单（version/installer/sha256/目录/port/
   recorded_at），损坏读 None；journal 标量白名单、prev 只认
   64hex、尾读封顶 64KB。
6. **facts/verdict 崩**：`numeric_fact(10**400)` OverflowError、
   evil int/str 子类钩子崩；verdict 计数垃圾崩/回吐。现 facts
   exact 类型、巨 int 结构封顶（保阈值比较语义）、子类读
   other；verdict 计数/state/event 判定后回填，垃圾 fail-closed。

## 验证

守卫 `tests/test_state_check_20261228.py` 先红 6 后绿 6；
窄回归守卫 + dual-engine selfupgrade state（真 TS 核心）
10 passed（`--noconftest` 高载标注，终态以 CI 为准；首跑
稀疏树缺 sidecar TS 3 红，扩 sparse 后全绿）；ruff F,E9 净；
premerge 脚本不在稀疏树未跑如实；tests 零删除。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）；垃圾快照今后 load/转移 fail-closed
可读拒绝，须人工修 state.json。未验：CI 终态、全量
conftest、常驻旧树、Windows 真机、真账号。
