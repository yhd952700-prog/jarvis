# ANCHOR-CHECK 2026-12-26 锚点核查

基线 integration `278e51a2a`。范围全仓 markdown 716 份（登记后 717），带 `#` 片段链接 496 条：同文件 296、跨文件 196、外部 2（只登记不探活）、空片段 2。代码块/代码段内示例排除。锚点按 GitHub 标题 slug 规则核（小写、去标点、空格转连字符、重名 -1/-2），`#L<n>` 行号锚按目标文件行数核。

## 真缺陷 13 处（守卫先红 1 failed）

- 标题改名/ slug 算错 6：MASTER-TASK-LEDGER §11.2 锚多一连字符、DELIVERY-CHECKLIST §7.2 锚指向旧标题（2 处引用）、saga 目录「在 Jarvis AI OS 中」旧名、multi_agent「黑板模式」应为「黑板模式详解」（2 处）。
- 目录死条目 2：api-rate-optimization / caching-strategies 目录列「Python 实现示例」，正文无此节，删目录行不造假节。
- 无目标锚 1：skills/config-health 指向不存在的 `#pretooluse-cost-opt-in`，去链接、成本说明本就在上文。
- 行号锚越界 4：archive/Y1_AUDIT_REPORTS 三处 `app.py#L95/L367/L380`（现文件 86 行，历史行号去链接保留标签）；audit-api-contract `_enforcement.py#L201-L218`（现 205 行，`describe()` 在 L188，改 L188-L205）。

其余 `#L` 行号锚 18 处在目标行数内，保留。非 markdown 目标片段 164 条中行号锚同规则核，越界即上列 4 处。

## 修复与守卫

- 上列 13 处全修，形状/内容口径不动。
- 守卫 `tests/test_anchor_check_20261226.py`：全仓 markdown 锚点必须可达、行号锚不越界；缺文件归 doc-check 守卫管，不重复。先红后绿，含 doc-check 共 3 passed（`--noconftest`，主机高载如实标注，终态以 CI 为准）。

## 续批 b：审计锚残留面（2026-12-27）

基线 integration `fc2c55980`。前批 markdown 锚点已合入不重做；本批查
`kernels/audit` external_anchor / transparency_anchor / inclusion_proof /
trusted_timestamp（retention_anchor 已 retention-check-b 覆盖）。新唯一
形状权威 `src/common/anchor_value.py`（通用判定委托 audit/retention/
policy value）。探针先实证，守卫
`tests/test_anchor_check_b_20261226.py` 先红 6 后绿 6。

真缺陷与修复：

1. **法定人数门槛可篡改**：存量 bundle `threshold=0` 零成员验 True，
   bundle 而非 authority 定门槛。现 authority 自身 quorum 为准，
   bundle threshold/members 须与 authority 一致；token 记录整形状判定
   （exact keys、b64、gen_time、cert 去重），垃圾成员/重复 cert/bool
   quorum 构造拒绝；root_of_trust 垃圾 bundle 回 False 不崩。
2. **旧根包含证明永假**：prove_inclusion 用全部 leaves 建证明，发布后
   再 append，旧 published root 的证明永远验不过。现只用该根覆盖的
   leaves；负 root_index 不再 wrap 到最新根，bool/str index、
   checkpoint 判定；record 裸串 siblings 逐字拆、容器 root repr 骑行
   全拒绝；leaf_count=0 自洽检查不再崩、回 False。
3. **外部锚垃圾崩/骑行**：verify_inclusion_proof/STH verify/receipt
   verify 垃圾形状裸崩，from_record int()/bool() 强转、裸串 proof 拆字、
   `self_attested="false"` 读 True、容器字段骑行。现全判定 fail-closed
   回 tuple/ValueError；publish 非 64-hex 根拒绝且不入账；transport
   回垃圾不入账；load 有界 JSONL、exact keys、额外 secret 字段拒绝、
   self_attested 须与加载口径一致。
4. **透明日志伪造前任**：verify_receipt 只比 prev_entry.digest 字段，
   复制 digest 的伪造前任（未签名未重算）照过 linkage。现前任须
   签名+digest 重算+seq 连续全验；publish 容器/空根不再签入日志；
   verify 垃圾回 False；load 有界、exact keys。
5. **时间戳形状**：TimestampToken 容器 cert/字符串 der、bundle
   gen_time 垃圾崩、quorum 裸串 members 逐字拆、TSA URL 任意 scheme/
   userinfo、verify 垃圾崩、HTTP 响应无界读。现全判定；openssl 缺失
   verify 回 False；key_size 白名单。

验证：守卫 6 passed；回归 external/transparency/inclusion/anchor
**43 passed**（`--noconftest` 高载标注）；timestamp/quorum 回归
14 例因 tools venv 缺 pyasn1（既有环境，DER fail-closed）未跑通，
终态以 CI 为准，如实标注。ruff F,E9 净。残留：存量坏记录只拒绝
不回写（删数据待 Hughes 批）；真外部日志/真 TSA 未验（Hughes
安装后自己接通）；CI 终态、全量 conftest、常驻旧树未验。
