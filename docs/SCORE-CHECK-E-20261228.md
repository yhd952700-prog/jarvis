# SCORE-CHECK-E 20261228

评分残留新形状（score 首批/b/c/d 已判定面未重做）。探针只
临时目录先实证全中。判定仍归唯一权威
`src/common/score_value.py`（空格 token 命名空间/leet 委托
principal/retention、粘连标注委托 space `_glued_label`、
metadata 粘连 PII 键下划线拆分变体委托 redaction/privacy，
不另立副本）。24 家嘲讽按 Hughes 令常开到变态真狠。
注：原派 badge-check claim 冲突 rc2（badge-check-c 另一线
running），按防撞车规矩让位换不冲突面 score-check-e。

## 真缺陷与修复

1. **空格 token 命名空间/leet/粘连标注第二身份照骑**：
   `teacher account:alice`/`lead human密alice`/`team nu11`/
   `team taxid<数字>` 照作 feedback/entry id 与裸名并存，
   整标签面早已拒绝。现逐 token 判定拒绝；`Alice Smith`/
   `read:docs guide`/`café ★`/`Acme Corp`/`null corp`/
   `account manager`/裸邮箱/token_count 保留。
2. **中文括号包裹/全角分隔身份照骑**：`【alice】`/`《alice》`/
   `「alice」`/`〔alice〕`/`alice：bob`/`alice－bob`/
   `alice＿bob` 照骑 id 与已知维度名。现拒绝；café/纯 CJK
   名/ASCII 连字符下划线点/`llama3:8b` 保留。
3. **metadata 粘连 PII 键照骑**：`taxid`/`driverlicense`/
   `socialsecurity`/`creditcard` 照骑 entry metadata，
   下划线拼写早已拒绝。现拒绝；author/token_count/
   country_code 保留。

## 验证

守卫 `tests/test_score_check_e_20261228.py` 先红 4 后绿 4；
窄回归 score d+e 8 passed / 1 红（d 批
`password manager notes`/`token count 5` 散文被上游
auth split-secret/profile 标注误伤，干净 integration 树
同测同红、非本批引入，待 secret 面配套；全批高载超时
无输出如实）；`--noconftest` 高载标注，终态以 CI 为准；
ruff F,E9 净；premerge 脚本不在稀疏树未跑如实；tests
零删除。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）；overall 无维度分数既有 API
形状待 Hughes 定，未自创门槛。部署注意：上述拼写今后
拒绝，散文名与裸邮箱保留。未验：CI 终态、全量
conftest、常驻旧树、Windows 真机、真模型。
