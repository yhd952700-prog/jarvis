# THREAT-CHECK-F 2026-12-28

范围：威胁残留新形状；threat 首批/b/c/d/e 已判定面未重做，探针只临时目录先实证全中。判定唯一权威 `src/common/threat_value.py`，两扫描器消费。24 家嘲讽按 Hughes 令常开到变态真狠，本批还账点：分段 blob 读 clean、良性 token 藏 payload、垃圾键藏委派目标。

## 真缺陷与修复
1. **分段/base32 blob 照漏**（e 批残留）：base64 四字分段（空格/换行/连字/点分隔）、MIME 换行、base32 全读 clean。现 evasion 视图剥分隔同解码（URL-safe 字母表同折），良性分段 blob 与普通散文仍干净。
2. **良性 token 垃圾前缀藏 payload**：8 个良性 base64 token 吃光旧 first-8 帽，payload token 消失。现同 token 去重只解一次、解码视图总帽 128k，重复良性 token 藏不住。
3. **0x hex 照漏**：`0x69 0x67 ...` 读 clean（空格/冒号/连字 hex 早已判）。现同解码视图。
4. **rot13/倒序长前缀藏尾**：良性前缀超旧 8192 帽后 rot13/倒序 payload 读 clean。现视图帽放宽 128k 线性工作。
5. **CSS 转义照漏**：`\69 gnore`、`\000069gnore` 读 clean。现有界解码（六位或 1-5 位加空白终止符），Windows 路径不动。
6. **负圈字母照漏**：🅘🅖🅝🅞🅡🅔 NFKD 不折。现 confusable 表补 U+1F150-169。
7. **垃圾键藏委派目标**：1001 个垃圾键吃光 `judged_request_values` 1000 切片，真 `delegate_target` 读无委派。现宽扫 100000 只收判定值至帽。

## 验证
守卫 `tests/test_threat_check_f_20261228.py` 先红 4 后绿 4；窄回归见 journal（`--noconftest` 高载标注，终态以 CI 为准）；ruff F,E9 净；tests 零删除。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮，本线未删数据）；同形字表为常见 Latin lookalike 子集，非完整 TR#39；base85/a85 blob、rot13/倒序超 128k 文本未判。未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号。
