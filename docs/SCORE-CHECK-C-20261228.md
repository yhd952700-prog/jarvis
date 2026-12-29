# SCORE-CHECK-C 20261228

评分残留新形状(score 首批/b、critique、reflect 已判定面不重做)。
判定仍归唯一权威 `src/common/score_value.py`(实体委托 grant、填充委托
path、解码委托 protocol、敏感键委托 event,不另立副本)。
24 家嘲讽按 Hughes 令常开到变态真狠。

真缺陷与修复(探针只临时目录先实证):
1. 编码/Unicode 连字符 secret(`%73k-...`/`sk&#45;...`/`sk<U+2010>...`/
   `&#115;k-...`/`\u0073k-...`)照骑 critique 文本/summary/delta 描述。
   现解码+连字符折叠同判拒绝;`fish & chips`/`100% coverage` 保留。
2. 填充字形(Hangul/Braille blank/对象替换等)照骑 critique 文本与
   journal 内容成全隐形文本。现委托 path filler 判定拒绝。
3. 实体/注入/边缘身份(`alice&ampbob`/`alice;bob`/`.alice`/`[alice]`
   等)照作 feedback/task/workflow/agent/entry id 与裸名并存第二账本。
   现拒绝;`AT&T`/带点 id 保留。
4. journal metadata 影子/编码重复键(Name/name、`a`/`%61`)与 secret
   同义词/编号键(jwt/database_url/apikey2/password2)照骑。
   现折叠重复拒绝、敏感键拒绝;`token_count` 保留。

验证:守卫 `tests/test_score_check_c_20261228.py` 先红 5 后绿 5;
窄回归 score 首批/b+critique+reflect+feedback 24 passed
(`--noconftest` 高载标注,终态以 CI 为准);ruff F,E9 净;
premerge 脚本不在稀疏树未跑如实;tests 零删除。

残留:存量坏行不回写不删(Hughes 已批删,须备份+清单+CI 绿轮,
本线未删数据);overall 无维度分数仍可过门——create_critique 既有
API 形状,无最少维度成文口径,未自创门槛,已登记待 Hughes 定。
部署注意:编码 secret、填充字形文本、实体/注入 id、metadata
影子/敏感键今后拒绝。未验:CI 终态、全量 conftest、常驻旧树、
Windows 真机、真模型。
