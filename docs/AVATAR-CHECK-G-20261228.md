# AVATAR-CHECK-G 2026-12-28

范围：头像残留实体/注入/编码 secret/同义词键/垃圾前缀
形状。avatar 首批/b/c/d/e/f、mascot-b/c/d/e、profile-d/e/f
已判定面未重做。探针只临时目录先实证全中。判定仍归
唯一权威 `src/common/mascot_value.py`：身份形状委托
principal、命名实体委托 grant、解码委托 protocol，不另
立副本。24 家嘲讽常开到变态真狠，本批还账点：头像身份
还能被实体/注入冒充、编码 secret 进 detail、jwt 等同义
词键进 journal、垃圾前缀藏真协作者。

## 真缺陷与修复

1. **实体/legacy/注入/边缘身份**：`alice&ampbob`/
   `alice&copybob`/`alice&#97;`/`alice&sol;bob`、
   `alice;bob`/`alice|bob`/`alice?bob`/`alice,bob`/
   `alice#bob`、`.alice`/`-alice`/`[alice]`/`(alice)`/
   `alice..bob` 照作 agent/avatar id、payload 键（含
   `a` 旁 `&#97;` 第二身份、`&#116;oken`）、协作者与
   activity task_id，与裸身份并存——profile/context 面
   早已拒绝。现拒绝；`AT&T`/`100%`/`★`/café/中文/
   `llama3:8b` 保留，事件类型（非身份）不受影响。
2. **编码/Unicode 连字符 secret**：`%73k-…`/`sk&#45;…`/
   `sk&hyphen;…`/`&#115;k-…`/`s%6b-…` 与 `sk<U+2010>…`/
   `sk<U+2212>…` 照骑 detail/id/payload。现解码（protocol
   权威）+连字符/legacy 实体分隔同判拒绝；
   `100% coverage`/`fish & chips` 保留。
3. **secret 同义词 payload 键**：jwt/signature/csrf/dsn/
   database_url/connection_string/backup_code/access_key/
   master_key/auth_code/verification_code/one_time_code/
   apikey2 照进 journal payload 与 detail。现丢弃；
   country_code/token_count 保留。
4. **垃圾前缀藏真行**：10000 空行藏协作者、200000 空行
   藏 seen id、100000 未知键藏已知 prompt。现廉价行不
   吃判定预算、未知键满帽后非已知键廉价跳过，已知键
   在哪都判定。
5. **persist 实体段**：`alice&ampbob.db`/`alice&#97;.db`
   是 db 文件第二拼写。现拒绝；`my avatar.db` 保留。

## 验证

守卫 `tests/test_avatar_check_g_20261228.py` 先红 5 后绿
5 passed。窄回归 avatar c–g+mascot b–e+事件类型+
profile-f **76 passed / 8 errors**（`--noconftest` 高载
标注；8 errors 为 mascot-b fixture 在 --noconftest 下
缺 bounded_duration 的基线问题，HEAD 同缺，与本批无关；
终态以 CI 为准）；ruff F,E9 净；premerge 脚本不在稀疏
树未跑如实；tests 零删除。

残留：存量坏行读面清洗不回写不删（Hughes 已批删，须
备份+清单+CI 绿轮，本线未删数据）。部署注意：实体/
注入/边缘头像身份、编码 secret、今后拒绝/丢弃，存量
此类行读无效。未验：CI 终态、全量 conftest、常驻旧
树、Windows 真机、真账号。
