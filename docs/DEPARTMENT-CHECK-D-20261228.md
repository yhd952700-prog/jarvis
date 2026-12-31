# DEPARTMENT-CHECK-D 2026-12-28

部门核查续批 d。判定仍归唯一权威 `src/common/space_value.py`
（`department_or_none` / `binding_row_out`），PII/secret 判定委托
redaction/privacy/retention，不另立副本。24 家嘲讽按 Hughes 令
常开到变态真狠；本批还账点：标注 PII/同义词 secret 部门值、
leet 敏感拼写、绑定行同义词部门键、冒号/逗号间距双标签。

## 真缺陷与修复
1. 标注 PII 部门值照骑：`身份证号-<号码>`/`voter-id-<value>`/
   `credit-score-750`/`取件码-<码>` 照作部门，tag/文件名面早已
   拒绝。现分隔折叠副本委托 `pii_violations`/`_joined_secret`，
   前缀 token 委托 `_is_pii_key`/`_is_plaintext_field`（值尾带
   数字或长 >=12 才拒绝）；`password manager`/`token count`/
   `magic link`/`credit score`/`身份证号`/`password-manager`
   散文保留。
2. 同义词 secret 部门值照骑：`magic_link-`/`invite_code-`/
   `reset_code-`/`api_key-`/`password-` 带值照骑。现同上拒绝。
3. leet 敏感拼写照骑：`passw0rd`/`s3cret`/`t0ken`。现委托
   privacy 明文字段判定（digit/@ 标记 leet 形）拒绝。
4. 绑定行同义词部门键：`dept`/`division`/`team`/`unit`/
   `department_id`/`department_name` 等 beside `department`
   呈现第二部门，单独出现读未设置。现整行 fail-closed 拒绝；
   `note`/`author`/`token_count` 无关键保留。
5. 冒号/逗号间距双标签：`Team : Alpha` 与 `Team: Alpha` 两
   标签、`Team:  Alpha` 直达面拒绝而注册面折叠、`sales , ops`
   第二拼写。现折叠空格串与标点前空格为一标签；tab 仍拒绝。

## 验证
守卫 `tests/test_department_check_d_20261228.py` 先红 5 后绿 6；
连 department 首批/b/c 共 21 passed；窄回归 company c/d/e/f +
space e/f + isolation-c + profile-g + tag-d 45 passed
（`--noconftest` 高载标注，终态以 CI 为准）；ruff F,E9 净；
premerge 脚本不在稀疏树未跑如实；tests 零删除。途中窄回归
1 红为稀疏树缺 sidecar 致 ratio 判定 fail-closed，补 sidecar
后全绿，非本批引入。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI
绿轮，本线未删数据）；裸邮箱部门仍拒绝（部门非身份面，未改
定版）；`tbd`/`unknown`/`placeholder` 无成文保留规则，未自创
门槛。部署注意：上述拼写今后拒绝，间距变体今后读规范标签。
如实未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、
真账号。
