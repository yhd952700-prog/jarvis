# CONSENT-CHECK-I 2026-12-28

同意残留影子形状核查续批 i。判定仍归唯一权威
`src/common/grant_value.py`，不另立副本。探针只临时目录先实证全中；
consent a/b/c/f/g/h、grant a–j、gdpr 已判定面未重做。

## 真缺陷与修复

1. **冒号影子身份**：`CON:ads`（设备流）、`alice::$DATA`（默认数据流）、
   `a::b`、边缘冒号 `alice:`/`:alice`、冒号邻空格 `alice: ads` 照作
   同意身份与裸名并存——审批组件身份全拒冒号，grant 面却接受。
   现 `_colon_shadow` 拒绝；模型冒号 `llama3:8b`、版本点 `1.0`、
   邮箱、空格 purpose 保留。
2. **百分号编码影子身份**：`alice%3aads`、`%2e%2e%2falice`、
   `alice%2fbob`、`alice%5cbob`、`alice%00bob`、`human%3aalice`、
   双重编码 `%252e%252e%252falice` 照骑，alice 撤回撤不到。
   现 `_encoded_shadow` 拒绝编码分隔符/控制符及解码后
   保留/命名空间/穿越形状；散文裸百分号 `100% coverage` 保留。
3. **行首组合标记**：U+0301+alice 照作身份、reason、evidence，
   渲染在虚线圈上是第二视觉身份。现 `_leading_mark` 三面拒绝；
   组合重音 café 保留。

## 验证

守卫 `tests/test_consent_check_i_20261228.py` 先红 3 后绿 3；
窄回归 consent/grant 各批 `--noconftest` 高载标注（终态以 CI 为准）；
ruff F,E9 净；tests 零删除。

## 残留与部署注意

存量坏行读面清洗不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）。
冒号影子/编码影子同意身份、行首组合标记文本今后拒绝，
存量此类行读无效。未验：CI 终态、全量 conftest、常驻旧树、
Windows 真机、真账号。
