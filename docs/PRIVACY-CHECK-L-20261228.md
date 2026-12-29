# PRIVACY-CHECK-L 20261228

范围：隐私残留新形状；privacy 首批/b/c/e/f/g/h/j/k、gdpr/pii/
redaction/leak/sensitivity 已判定面未重做，探针只临时目录
先实证全中。判定仍归唯一权威 `src/common/privacy_value.py`
（变体委托 catalog、包裹保留委托 principal_names，不另立
副本）。24 家嘲讽按 Hughes 令常开到变态真狠。

真缺陷与修复：
1. leet/QP/同义词明文字段照骑：`p@ssword`/`s3cret`/`t0ken`/
   `api-k3y`/`pass=77ord`/`reset_code`/`magic_link`/
   `invite_code`/`activation_code`/`license_key` 照进轮换
   元数据与审计记录。现 leet 第二折叠、QP 解码、同义词补
   字段/后缀；`token_count`/`author`/`license_note`/
   `country_code` 保留。
2. QP/拆分 secret 照骑：`=73k-...`/`sk_-...`/`s_k-...`/
   `=67hp_...` 照进 note 与记录。现 QP 解码、下划线拆分
   同判；`a=20b` 散文保留。
3. QP/变体/注入身份第二账本：`alice=20bob`/`alice。bob`/
   `alice‐bob`/`agent∶alice`/`«null»`/`alice;bob` 照作
   Space/key 身份与裸名并存。现委托 catalog/principal
   权威拒绝；`alice.bob`/`mary-ann`/café/`AT&T`/`a=b` 保留。
4. 记录影子键与包裹链字段：`=6e` 旁 `n` 双骑、`[hash]`/
   `«hash»` 照进记录体。现 QP 规范键去重、包裹 hash 同拒。

验证：守卫先红 4 后绿 4；窄回归 privacy 各批 56 passed
（`--noconftest` 高载标注，终态以 CI 为准）；gdpr/pii/leak
128 passed / 9 红为稀疏树缺 sidecar/error_types 基线；
ruff F,E9 净；premerge 脚本不在稀疏树未跑如实；tests 零删除。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。部署注意：leet/QP/同义词明文字段、
QP/拆分 secret、QP/变体/注入 Space/key 身份、QP 影子键与
包裹 hash 今后拒绝。如实未验：CI 终态、全量 conftest、常驻
旧树、Windows 真机、真账号。
