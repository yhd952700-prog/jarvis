# PKCE-CHECK-E 20261228 授权校验核查续批

唯一形状权威 `src/common/pkce_value.py`；S256 计算权威
`src/common/pkce`（Authlib），verifier 强度 TS 核心
（`sidecar/src/pkce-verifier-judgement.ts`）铸造面同判，
verifier 原文不进 IPC。pkce 首批/b/c/d 与 oauth a–f
已判定面不重做，探针只临时目录假值先实证全中。

真缺陷与修复：
1. 可预测 verifier 残留照铸照兑：顺序串
   （abc…XYZ、012…abc、逆序）、键盘串（qwerty…）、
   镜像串、长周期重复（周期 17/22/32、两半相同）
   distinct ≥16 且周期 >16，绕过 pkce-check-d 强度门，
   过铸造/pending/兑换三面——看见 challenge 的人猜得
   出 verifier，PKCE 形同虚设。现强度事实扩为
   distinct + 重复周期（≤64 且至少重复两次）+
   可预测跑（顺序/键盘/镜像，≥12 拒绝）；铸造
   （TS 核心事实）、pending、兑换三面同判。生成的
   随机 verifier 与 RFC 向量远在门上。旧等价测试
   重复/顺序向量配套换强向量（只加强）。
2. 可预测 challenge 形状照进授权 URL：`A`*43、顺序串
   标 S256 照过 `challenge_or_none`。现同一强度门判
   challenge 形状，真 S256 摘要随机形不误伤。

残留：存量坏行读面清洗不回写不删（Hughes 已批删，
须备份+清单+CI 绿轮，本线未删数据）。部署注意：
可预测 verifier 的存量 pending 今后拒绝兑换，重新
发起即可。未验：CI 终态、全量 conftest（窄回归
标注）、常驻旧树、真厂商账号、Windows 真机。
