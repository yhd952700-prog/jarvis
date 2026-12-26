# 笔记核查 2026-12-26

范围：落盘的 note/notes 字段（空/空白/非字符串/超长、
网关 cap 与内部调用方、落盘去向）。

## 核查结论

- 网关面多数已 cap：知识版本备注 2000、会议纪要备注
  5000、记账备注 500、计划步骤备注 2000、组织导出
  备注 500。响应面 note（未归属记忆/知识）是服务端
  文案非输入，不改。
- 真缺陷一：权限中心决定备注两面都无 cap——网关
  DecidePost 无 max_length，服务层直调无类型校验，
  超长备注无界进 decision_note，非字符串崩 sqlite
  绑定。
- 真缺陷二：知识/会议/记账三面网关有 cap，但内部
  调用方绕过网关时无 cap 无类型校验——list 备注被
  str() 化存进版本行，或崩 sqlite 绑定，超长无界
  落盘。

## 修复

新唯一权威 `src/common/note_value.py`
（`note_or_none(value, max_chars)`，各面 cap 与网关
同口径：决定 1000 / 知识 2000 / 会议 5000 / 记账
500）：非字符串或去空白后超长读 None，写面拒绝
（决定留 pending 可重试、入库/纪要/记账抛错），
不静默截断人类记录；合法备注去空白落盘，纯空白
存 ""。网关 DecidePost 同步 max_length=1000。

登记残留：多模态 perceive 的 note 说明是瞬态文本
（不落盘、原样回 combined_text），Form 面未封顶，
未在本批改；合规 notes、计划 rollback_note 等
内部字典面未逐一归一。

## 验证

新测 `tests/test_note_check_20261226.py` 先红（权威
缺失）后绿 4 passed（见 JOURNAL-note-check-20261226.md）。
主机高载 --noconftest 轻测，终态以 CI 为准。

未验：CI 终态、常驻旧树未含修复、真模型、openapi
再生（DecidePost max_length 变更待 ci-watch 同步轮
核对）。
