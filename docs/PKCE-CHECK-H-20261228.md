# PKCE-CHECK-H 20261228 登录校验核查续批

唯一形状权威 `src/common/pkce_value.py`；S256 计算权威
`src/common/pkce`（Authlib），verifier 强度 TS 核心
（`sidecar/src/pkce-verifier-judgement.ts`）铸造面同判，
verifier 原文不进 IPC。pkce 首批/b/c/d/e 与 oauth a–j
已判定面不重做（f/g 停线未开工，本批接管），探针只
临时目录假值先实证全中。24 家嘲讽按 Hughes 令常开到
变态真狠，本批还账点：结构化可预测 verifier/challenge
照铸照兑照进授权 URL。

真缺陷与修复：
1. 交错字母（aAbBcC…）、成对/三连字母（aabbcc…/
   aaabbb…）、stride-3 字母表（aA0bB1…）照过铸造/
   pending/兑换：顺序跑藏在 stride 子序列里，相邻跑
   判定看不见，distinct 与周期门全过。现可预测跑扩
   stride 2/3/4 子序列（子跑 ≥10 拒绝）；随机 verifier
   1000 例零误伤，RFC 向量保留。
2. 计数块照骑：hex/base36/base62 成对或三连计数
   （00 01 02…、000 001 002…）distinct 达标、无相邻
   跑、无周期。现宽度 2/3/4、任意偏移、恒定步长
   ≥8 块拒绝；真随机 hex（distinct 16）1877 例零误伤。
3. 弱词递增照骑：password0password1… 弱词重复换尾
   数字绕周期门。现委托 token placeholder 唯一权威
   （不另立弱词表）同判拒绝。
4. 截断重复照骑：周期 > len/2 的块加其前段重现
   （51 字符块 + 前 35 字符）旧周期门只认至少两整
   tiling。现长精确重叠（≥12）即周期；TS 核心
   period 上限同步放宽到 length（拒绝而非 bad_facts）。
5. 上述结构化形状满足 S256 challenge 形状时照进授权
   URL（交错/stride-3/计数块 43 字符形）。现同一强度
   门判 challenge，真 S256 摘要随机形不误伤。

残留：存量坏行不回写不删（Hughes 已批删，须备份+
清单+CI 绿轮，本线未删数据）；已知短语串（如 pangram
+数字）无成文词表规则，未自创门槛。部署注意：结构化
可预测 verifier 的存量 pending 今后拒绝兑换，重新发起
即可。未验：CI 终态、全量 conftest（窄回归标注）、
常驻旧树、真厂商账号、Windows 真机。
