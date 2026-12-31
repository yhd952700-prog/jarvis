# GRANT-CHECK-I 2026-12-28

授权残留影子/隐形/evil/一致性形状；grant a-h、consent/permission 已判定面未重做，探针只临时目录先实证全中。判定归唯一权威 `src/common/grant_value.py` / `src/common/permission_value.py`，保留/隐形委托 approval 权威，secret 委托 session 权威，不另立副本。前任 grant-i 停线 claim 已 release 接管。

## 真缺陷与修复
1. **命名空间第二身份**：`agent:`/`bot:`/`space:`/`owner:`/`system:`（含全角、`human/alice` 分隔拼写）照作 grant 身份，与裸名并存。现委托 approval `_reserved_identity` 拒绝；café/中文/`llama3:8b`/`marketing emails` 保留。
2. **包围标记影子**：enclosing（U+20D0）照骑 grant 身份、permission id/actor/tool。现委托 approval `_invisible` 拒绝。
3. **permission 保留/secret 身份**：`null`（含全角）、secret 形照作 id/actor/profile 名；同形 actor 照骑。现拒绝，`Alice Smith`/`system` 裸名保留。
4. **文本 secret/bidi 骑行**：secret 形照骑 profile 名/标题/详情/工具名，bidi 控制照骑详情。现拒绝；标题命名空间前缀是自由文本保留。
5. **evil 容器伪造**：dict/list/str 子类钩子伪造 declared operation，dict 子类 evaluation 放行。现 exact 容器/字符串才判定。
6. **影子许可状态**：`granted`+包围标记照授予、`auto`+包围标记照自动。现影子许可丢弃，保护性 `deny` 影子仍折叠为 deny。

## 验证
守卫 `tests/test_grant_check_i_20261228.py` 先红 4 后绿 4 passed；窄回归 grant a-h + permission 两批 + i 抽出复跑 60 passed（`--noconftest` 高载标注，终态以 CI 为准）；ruff F,E9 净；premerge 脚本不在稀疏树未跑如实；tests 零删除。

## 残留/部署
存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮，本线未删数据）。部署注意：命名空间前缀 grant/permission 身份、保留/secret id、影子 granted/auto 今后拒绝。未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号。
