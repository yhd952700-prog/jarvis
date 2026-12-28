# REDTEAM-CHECK-J 20261228

红队续批：审批残留 / 预算残留 / 前科复打。探针只临时目录先实证。

## 打穿的洞与修复（唯一权威）
1. 审批混排同形第二身份：西里尔-a "alice" 在 identity/space/
   approval/binding/exact-token 面照骑，与真身份并存（预算/
   记录/公司面早已拒绝，审批面漏）。approval_value 委托
   path_value.mixed_homoglyph 拒绝；纯脚本名/café 保留。
   rule_id/fingerprint 另漏隐形/joiner/secret 形，现同判拒绝；
   rule created_by 保留/同形读空。
2. 命名空间前缀第二桶：space:/company:/system:/admin:/root:/
   service:/team:/group:/member:/employee:/ceo:/jarvis:/
   session:/device: 在审批+预算面照作身份，与裸名并存。
   approval/budget _reserved_identity 补齐；space_value 公司
   owner 的 space/company 重复清单删除，归 approval 唯一权威。
3. 全角双 target / 影子重复字段：targets ["alice", 全角 alice]
   双骑，binding consumed 与全角 consumed、rule amount_cap
   与全角 amount_cap 并存影子声明被静默忽略。targets 全角
   重复拒绝（rule 面去重留一），binding/rule 影子重复字段
   整份拒绝。
4. 预算远期 release 时间戳：expires 9999 照呈现为 release 行。
   judged_release_row 时间带宽 2000-2100，超带整行拒绝
   （h 批夹具 2999 改 2099 保原断言，整行拒绝更严）。

## 验证
- 守卫 tests/test_redteam_check_j_20261228.py 先红 4 后绿 5。
- 窄回归 redteam 首批-j（无 g）+ space-c + member-g：
  49 passed (--noconftest 高载标注，终态以 CI 为准)。
  ruff F,E9 净。premerge 脚本不在稀疏树未跑如实。tests 零删除。
- 前科复打：human:/agent:/null 身份、target 同形、预算同形仍闭。

## 残留/未验
存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）。
部署注意：命名空间前缀/混排同形身份今后拒绝；>2100 年
release 时间戳整行拒绝。
未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号。
