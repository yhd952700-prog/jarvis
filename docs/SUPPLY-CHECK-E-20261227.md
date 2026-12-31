# SUPPLY-CHECK-E 20261227

供应链核查续批 e：残留 exact/secret/无界/一致性形状。supply 首批/b、
sbom a/b、license a-d、notice a-d 已判定面未重做，探针只临时目录先
实证全中。判定仍归唯一权威 `src/common/sbom_value.py`。

## 真缺陷与修复

1. **影子身份**：NFD/NFC 与 NBSP 拼写的组件名是两个身份、重复检
   查漏检；CGJ/变体选择符/非字符/纯组合标记名照进 SBOM。现
   `_text` NFC+Zs 折叠、隐形拒绝、须可见基字；重复 norm 含空白折叠。
2. **垃圾版本/spec**：组件 version `banana!!`/URL 照 ok，
   specVersion `1.99` 照过。现版本形状判定（PEP440/semver/短长
   git SHA/distro），specVersion 只认 `1.<一位>`。
3. **空许可证拼写**：`Proprietary-ish`/`All rights reserved`/
   `Custom proprietary license` 照过许可证门。现 proprietary/
   all-rights-reserved 读无许可证。
4. **marker 语法**：`and and and python_version == '3'`、链式比较
   照 pinned。现 or/and/not/比较递归语法，一比较一算子。
5. **漏洞重复/形状**：同一 package+id 重复计数，fixed/ecosystem
   垃圾照过。现去重保留最重 severity，fixed 版本形状、
   ecosystem 形状判定。
6. **重复扫描平方 + 重复判定**：duplicates 线性查找 20k 组件
   ~3s；`_text` 无缓存重复判定。现 dup norm 集 + 有界 lru 缓存。

## 验证

守卫 `tests/test_supply_check_e_20261227.py` 先红 6 后绿 6；窄回归
supply 首批/b + sbom a/b + candidate20 + 本批 48 passed
（`--noconftest` 高载标注，sbom 两测抽临时目录补 scripts 后绿，
终态以 CI 为准）；真实 SBOM 1040 组件 missing 265 与修前一致、
duplicates 0；ruff F,E9 净；tests 零删除。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）。
未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真上游报告
（CVSS 向量字符串仍 fail-closed 读 unknown）。
