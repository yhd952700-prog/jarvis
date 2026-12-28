# HUMAN-CHECK-D 20261227

真人核查续批 d：human a/b/c 已判定面未重做，探针只临时目录先实证全中。
判定仍归唯一权威 `src/common/human_value.py`。

## 真缺陷与修复
1. 影子身份分裂：NBSP/表意空格/多空格拼写是两个 participant/wait 身份，
   同一人双行、等待人匹配不上 viewer。现 NFC+Zs 折叠+空白收敛。
2. 非字符/无实质：U+FDD0–FDEF、U+FFFE/FFFF（各平面）、纯组合标记/纯 ZWJ
   照进 id/participant/question/text。现拒绝；ZWNJ 合法人名、ZWJ emoji 保留。
3. 空格/NBSP 拆分 secret 绕 exact 脱敏进 id/text/question/context/op-log
   label/notice kind。现相邻至多四 token 拼回扫描同判。
4. 假时间戳：created_at 0001 年/裸日期照呈现，op-log at="banana" 照呈现。
   现须带时间成分、年份≥2000、真实过去 ISO（300s 容差）。
5. evil 键钩子：participant/op-log/notice/wait 的 evil str 子类键在
   dict.get lookup 跑 eq 钩子崩判定。现 exact-str-key 视图 + items 迭代。
6. notice by_kind 无界：5000 个 kind 呈现 5000 键。现 distinct 封 1000，
   溢出折入未判定桶，总数仍对账。

## 验证
守卫 `tests/test_human_check_d_20261227.py` 先红 6 后绿 6 passed；
窄回归 human a/b/c/d + participant 首批/b 33 passed
（`--noconftest` 高载标注，终态以 CI 为准）；ruff F,E9 净；tests 零删除。

残留：存量坏行读面清洗不回写不删（Hughes 已批删，须备份+清单+CI 绿轮，
本线未删数据）。未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号。
