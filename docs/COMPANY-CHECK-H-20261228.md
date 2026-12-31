# COMPANY-CHECK-H 2026-12-28

公司核查续批 h（接管停线 g）。判定仍归唯一权威
`src/common/space_value.py`（标注文件名委托 redaction/
privacy，不另立副本）。24 家嘲讽按 Hughes 令常开到变态真狠。

## 真缺陷与修复

1. **身份/组织形态归属词干读 global**：principal/member/
   employee/staff/person/human/identity/subject/actor/
   worker/operator/admin/manager/chief/ceo/founder/
   director/controller/proprietor/shareholder/stakeholder/
   trustee/nominee/representative/delegate/proxy 及
   association/society/union/guild/chamber/federation/
   confederation/alliance/coalition/consortium/syndicate/
   cartel/trust/foundation/charity/nonprofit/cooperative/
   collective/institution/agency/bureau/ministry/
   authority/government 的裸词干与 id/slug/name/title/
   handle/urn/arn/x- 头拼写，照读无 Space global，
   owner/user/agent 与公司词干早已拒绝。现整份 meta
   fail-closed 拒绝；note/author/token_count 保留。
2. **中文括号包裹公司名重复键漏折**：【Acme】/《Acme》/
   「Acme」/〔Acme〕/〈Acme〉/『Acme』存储面拒绝，但
   重复判定键与裸名不同，影子公司绕过同名门；Acme、
   Acme：/Acme；同漏。现判定键折包裹/尾标点到裸名，
   存储名不改写。
3. **粘连标注 PII/secret 文件名照骑**：信用分750、
   银行卡<号码>、magiclink<value>、voterid<value>
   照作相对路径/manifest，分隔形早已拒绝。现 squashed
   stem 标签前缀委托 redaction `_is_pii_key`/privacy
   明文字段判定；notes/password-manager/author-alice
   散文文件名保留。

## 验证

守卫 `tests/test_company_check_h_20261228.py` 先红 3
后绿 3；窄回归 company/space/isolation/department
见 journal（`--noconftest` 高载标注，终态以 CI 为准）；
ruff F,E9 净；premerge 脚本不在稀疏树未跑如实；
tests 零删除。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。部署注意：上述归属拼写、粘连
标注文件名今后拒绝，中文括号包裹公司名今后与裸名同判
重复。如实未验：CI 终态、全量 conftest、常驻旧树、
Windows 真机、真账号。
