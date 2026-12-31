# PRIVACY-CHECK-M 20261228

范围：隐私残留新形状；privacy 首批/b/c/e/f/g/h/j/k/l、
gdpr/pii/redaction/leak/sensitivity/compliance-g 已判定面
未重做，探针只临时目录先实证全中。判定仍归唯一权威
`src/common/privacy_value.py`（覆盖线/边缘委托 principal、
joined-secret 委托 retention、PII 委托 redaction，不另立
副本）。24 家嘲讽按 Hughes 令常开到变态真狠。

真缺陷与修复：
1. 覆盖线/包裹/边缘身份第二账本：`a̶lice`/`[alice]`/
   `«alice»`/`(alice)`/`alice•`/`alice。` 照作 Space/key
   身份与裸名并存。现委托 principal overlay/edge 权威
   拒绝；alice.bob/mary-ann/café/AT&T/alice bob/中文保留。
2. 裸邮箱身份被拒：`alice@example.com` 被 secret 形状
   读空，与 principal 定版矛盾。现保留，标注邮箱仍拒绝。
3. spent 账本大小写三份：Alice/alice/ALICE 算三份已花，
   查一份退两份预算。现 casefold 合并首拼写胜、总和封顶。
4. 变体分隔 secret 与标注 PII 照骑：`magic•link <value>`/
   `invite⁄code <value>`、非 ASCII 分隔拆 secret
   `sk-密<token>`、身份证号/voter id/取件码标注值照进
   轮换元数据与审计记录。现委托 retention joined-secret
   与 redaction pii_violations 拒绝；password manager/
   token count/会议记录散文保留。
5. 记录影子键与链字段变体：`4uthor` 旁 `author` 双骑、
   `prev-hash`/`prev.hash`/`h4sh`/`[space_id]` 照进记录体；
   `p4ssword` 明文字段照骑（leet 表缺 4→a）。现 leet
   影子去重、链/space 字段变体同拒、leet 表补 4。

验证：守卫先红 4 后绿 4；窄回归 privacy 各批 60 passed
（`--noconftest` 高载标注，终态以 CI 为准）；compliance-g
绿，gdpr-i 1 红为稀疏树缺 sidecar 基线；ruff F,E9 净；
premerge 脚本不在稀疏树未跑如实；tests 零删除。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。部署注意：上述拼写今后拒绝，
裸邮箱身份保留，spent 大小写只算一份。如实未验：CI
终态、全量 conftest、常驻旧树、Windows 真机、真账号。
