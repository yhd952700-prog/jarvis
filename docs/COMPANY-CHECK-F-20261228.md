# COMPANY-CHECK-F 2026-12-28

公司核查续批 f。判定仍归唯一权威 `src/common/space_value.py`
（PII 委托 redaction、明文字段委托 privacy，不另立副本）。
24 家嘲讽按 Hughes 令常开到变态真狠。

## 真缺陷与修复

1. **裸公司词干/新归属词干读 global**：`holding`/`subsidiary`/
   `affiliate`/`parent`/`brand`/`store`/`merchant` 等裸词干，
   及 franchisee/licensee/dealer/retailer/wholesaler/
   conglomerate/acquirer/employer/entity/ultimate-parent/
   root-company 等新词干的 id/slug/name/title/handle/urn/arn
   与 x- 头拼写，照读无 Space global。现整份 meta
   fail-closed 拒绝；note/author/token_count 保留。
2. **布局 PII 键照骑**：身份证号/手机号/voter_id/
   credit_score/sexual_orientation/hiv_status/电表号/信用分/
   交易流水号/marriage_certificate/alarm_code 键照骑办公室
   布局值，文本面早已拒绝。现委托 redaction `_is_pii_key`
   拒绝；author/token_count/password manager 保留。
3. **标注 PII/同义词 secret 文件名照骑**：身份证号-<号码>.txt、
   voter-id-<value>、credit-score-750、invite_code-<value>、
   magic_link-<value> 照作相对路径/manifest，归档成员早已
   拒绝。现分隔折叠副本委托 redaction `pii_violations` +
   标签前缀委托 `_is_pii_key`/privacy 明文字段判定；
   notes.txt/password-manager.txt/credit-score-explained.txt
   散文文件名保留。
4. **包裹/变体公司名重复键漏折**：`[Acme]`/`«Acme»`/`Acme•`/
   `alice•bob` 存储面拒绝，但重复判定键与裸名不同，影子
   公司绕过同名门。现判定键折包裹/变体拼写到裸名，
   存储名不改写。

## 验证

守卫 `tests/test_company_check_f_20261228.py` 先红 4 后绿 4；
窄回归 company/space/isolation/department 全批 93 passed
（`--noconftest` 高载标注，终态以 CI 为准）；ruff F,E9 净；
premerge 脚本不在稀疏树未跑如实；tests 零删除。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。部署注意：上述归属拼写、布局
PII 键、标注文件名今后拒绝，包裹/变体公司名今后与裸名
同判重复。如实未验：CI 终态、全量 conftest、常驻旧树、
Windows 真机、真账号。
