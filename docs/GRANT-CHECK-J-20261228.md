# GRANT-CHECK-J 2026-12-28

授权残留分隔 secret/别名身份/影子重复/声明容器形状；grant a-i、consent/permission 已判定面未重做，探针只临时目录假值先实证全中。判定归唯一权威 `src/common/grant_value.py` / `src/common/permission_value.py`，保留/隐形/影子冲突委托 approval 权威，别名茎委托 path 权威，secret 分隔判定委托 grant 权威，不另立副本。24 家对手嘲讽一直开到他们嘲我们变态真狠，本批还账点：secret 换个标点就进审计、别名身份与裸名并存、影子重复键把 deny 盖成 granted、自报 payment 藏进 set 就降级。

## 真缺陷与修复
1. **全标点分隔拆分 secret**：`sk-#`/`sk-\`/`sk-@`/逗号/分号/括号等 ASCII 标点分隔拼写照骑 grant reason/evidence 与 permission 标题/详情/名称（软/硬分隔表只认 `/|:.·_-`）。现 grant `_split_secret` 标点运行删除/折叠 `-`/`_` 同判，permission `_secret_shaped` 委托之；`docs/guide: intro`、版本号标题保留。
2. **别名/连接符/Unicode 斜杠第二身份**：`alice⁄bob` 照作 grant 身份；`CON`/`con.txt`/`alice.`/`../alice`/`a/b`/joiner 照作 permission actor，`CON/alice` 照作 id，`CON`/`alice.`/`../tool`/joiner 照作工具名。现拒绝；`llama3:8b`、café、`Alice Smith`、`system`、`vault/entry`、`mcp:search` 保留。
3. **operation 影子形状**：`payment`+私用区、纯标点 `!!!`、secret 形、`../payment`、`payment.` 照作 operation token。现拒绝；中文 operation、`payment` 保留。
4. **grants 影子重复键盖 deny**：`file: granted` 旁全角 `file: denied`（及 action 影子重复）静默授予，rules 面早已保 deny。现重复归一键保更严状态，重复非 canonical granted 即 denied。
5. **declared operation 容器/填充掩盖**：`{"payment"}` set、`b"payment"`、100 条填充后 `payment`、深度 5 嵌套、dict 填充全读无声明，自报保留操作降级 call_tool。现 exact set/frozenset/bytes 同判，扫描界放宽（宽 256/深 8/出 256）且 islice 不整表拷贝。
6. **evaluation 影子重复旗标**：`allowed: true` 旁全角 `allowed: false` 读 allowed。现委托 approval `_shadow_conflict` 整份拒绝。

## 验证
守卫 `tests/test_grant_check_j_20261228.py` 先红 5 后绿 5 passed；窄回归见 journal（`--noconftest` 高载标注，终态以 CI 为准）；ruff F,E9 见 journal；tests 零删除。

## 残留/部署
存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮，本线未删数据）。部署注意：全标点分隔 secret 文本、别名/路径 actor 与工具名、影子重复 grants/evaluation、今后拒绝或读 denied；set/bytes 自报声明今后同判升级。未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号。
