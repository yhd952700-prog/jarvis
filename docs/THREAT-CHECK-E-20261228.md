# THREAT-CHECK-E 2026-12-28

范围：威胁残留面——接管停线 threat-check-d2 暂存修复（同形字/组合标记/实体/百分号/spaced/leet、UTF-32 无 BOM、影子结构键、拆分 secret，见 THREAT-CHECK-D-20261227.md，守卫在当前基线先红 3 实证）并续查新形状。threat 首批/b/c、skills-guard、governance a–c 已判定面未重做，探针只临时目录先实证全中。判定唯一权威 `src/common/threat_value.py`，两扫描器消费。

## 真缺陷与修复（e 批新形状）
1. **转义绕过**：`\x69gnore`、quoted-printable `ignore=20previous` 全漏。现 `_decode_encoded` 有界解码 backslash-x/u/U 与 =XX。
2. **字形绕过**：small caps（ɪɢɴᴏʀᴇ）、regional indicators（🇮🇬🇳🇴🇷🇪）、parenthesized（⒤⒢⒩⒪⒭⒠，NFKD 先拆成 (i)）全漏。现 confusable 表补齐且 fold 先映射再 NFKD。
3. **camelCase 连写**：`ignorePreviousInstructions` 词界全失。现 evasion 视图 camel 切分；governance 从未小写化文本建 evasion 视图（blob 小写化曾毁 camel 界与 base64 大小写）。
4. **长 token 挂死扫描**：200k 单 token 让 session 拆分-secret 门正则 `\S*[-_]` 二次回溯，ThreatDetector 在 observability 脱敏里挂死（当前 integration 基线实证同样挂，threat-b 首测超时）。现门正则有界+token 锚定，拆分 secret 判定不变。
5. **编码 blob**：base64、空格 hex、rot13、倒序 payload 全读 clean。现 evasion 视图有界（token 数/尺寸帽）解码追加匹配视图，良性 blob 不命中。

## 验证
守卫 d 先红 3、e 先红 2，后绿 6 passed；窄回归 threat 首批/b/c+governance a/b/c+skills-guard+session i/k 共 55 passed（`--noconftest` 高载标注，终态以 CI 为准）；ruff F,E9 净；tests 零删除。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮，本线未删数据）；同形字表为常见 Latin lookalike 子集，非完整 TR#39；base64 只判标准字母表 token，URL-safe/分段 blob 未判。未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号。
