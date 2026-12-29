# 发布核查续批 b（release-check-b 20261228）

范围：发布记录残留新形状；首批（假值串/容器）、packaging/package
已判定面未重做。探针只临时目录先实证全中。判定仍归唯一权威
`src/common/release_value.py`（标注/空格 token 委托 mascot、影子
拼写委托 retention shadow_word、敏感键委托 privacy），CLI 只接线。
24 家嘲讽按 Hughes 令常开到变态真狠。

## 真缺陷（已修）
1. 影子清单键双存：`【key】:False`/大写键 False 旁 exact True
   照过验收。现影子拼写同字段判定，冲突该项读 False；敏感键
   在清单内全 False。
2. 标注/空格 token 照骑：`my pin is 1234`/`teacher account:alice`/
   `password hunter2`/`credit score 750` 照进 changes 与文本字段
   过发布门（验收第 10 项禁明文凭证）。现拒绝；token count 5 /
   bank account explained / password manager notes 散文保留。
3. evil dict/str/list 子类崩校验（get/strip/iter 抛错原样崩）。
   现 exact 类型判定，坏形状显性拒绝不崩。
4. changes 无界：10 万条/百万字照过。现条数 4096、单条 8192
   字封顶，文本字段同封顶。
5. RECORD.json 重复键后值翻转：先写全 False 验收、后写全 True
   照过。现任一层重复键拒绝；影子顶层键（【version】/Version）
   与未知敏感键（bank_account）/未知标注值拒绝，干净未知键
   （author）保留。

## 验证
守卫 `tests/test_release_check_b_guards.py` 先红 5 后绿 6；
+首批守卫 11 passed；dual release record 3 passed
（`--noconftest` 高载标注，终态以 CI 为准）；ruff F,E9 净；
premerge 脚本不在稀疏树未跑如实；tests 零删除。

## 残留/未验
存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）。
部署注意：上述拼写/键今后拒绝发布记录，散文与干净元数据保留。
CI 终态、全量 conftest、常驻旧树、Windows 真机正式包/Release
（Hughes 批准门，未动）、真账号未验。
