# REDTEAM-CHECK-C 20261228

红队续批：机密外发残留 / 旧数据投毒 / 前科复打。Hughes 批六块
天花板 + 24 家对手 + 红队。判定仍归唯一权威
`src/common/router_value.py`（影子折叠委托
`principal_names.shadow_fold_text`，不另立副本），探针只临时目录
先实证全中。

## 打穿的洞（修复前）

1. **影子键/值**：同形 `sеnsitivity` 键、`cоnfidential` 值、
   连字符/点/驼峰键（`data-sensitivity`、`data.sensitivity`、
   `dataSensitivity`、`isSensitive`、`sensitiveData`）读不敏感，
   敏感任务改走云端。
2. **标记拼写**：`confidential!`、`(confidential)`、等级数字串
   `"2"` 读不敏感。
3. **本地词表缺口**：`local-only`、`no_cloud`、高敏感/敏感数据/
   仅本地 读不敏感。
4. **evil 子类/bytes**：list/str/tuple 子类里的声明、bytes 声明
   读不敏感（钩子不跑但也漏判）。
5. **审计日志 secret 键**：`api-key`、`passwd`、`private_key`、
   `bearer`、`access-key`、`pass_word`、`cookie` 骑进审计日志。

## 修复

- 键/标记判定走影子 squash（同形/全角/分隔/驼峰一身份）；
  本地词表补齐；数字串等级与数字同判。
- bytes 声明有界解码后同判，不可解码留本机；evil 子类/未知
  声明形状 fail-closed 留本机，钩子永不运行。
- 审计 secret 键影子 squash + 词表补齐，整键丢弃。
- `public`/`low`/`false`/None 仍不敏感；前科深埋/填充复打仍绿。

## 验证

守卫 `tests/test_redteam_check_c_20261228.py` 先红 4 后绿 5；
窄回归 redteam 首批/b + router-e + sensitive-routing 共
31 passed（`--noconftest` 高载标注，终态以 CI 为准）；
ruff F,E9 净；tests 零删除。存量坏行不回写不删（Hughes 已批
删，须备份+清单+CI 绿轮，本线未删数据）。部署注意：影子/
本地词表声明今后留本机，审计 secret 影子键今后丢弃。
未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真模型。
