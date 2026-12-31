# RECALL-CHECK-B 2026-12-28

回忆残留新形状核查。recall 首批 + memory a–g 已判定面未重做；
探针只临时目录先实证全中。判定归唯一权威
`src/common/memory_value.py`（新增 `judged_recall_enum` /
`judged_recall_tags`，影子折叠委托 principal 权威），不另立副本。
24 家嘲讽按 Hughes 令常开到他们嘲我们变态真狠；本批还账点：
影子枚举召回不到、垃圾标签过滤放宽、scope_filter 篡改崩、
准确率造假。

## 真缺陷与修复

1. **影子枚举召回不到**：kernel scope `ｌ7`、tier
   `ｌｏｎｇ＿ｔｅｒｍ`、type `ｓｅｍａｎｔｉｃ`、episodic outcome
   `ｓｕｃｃｅｓｓ` 与裸拼写各一份，recall 全够不着；存量影子
   type 标签（`ｓｅｍａｎｔｉｃ`）recall_type 精确比对也够不着；
   篡改行影子 outcome 不在 outcome 索引桶里同样丢。现
   `judged_recall_enum` 影子折叠匹配成员 value/name，recall /
   recall_type / remember / scope 匹配 / episodic find·get 全接线，
   get_by_outcome 有界扫 episode 本体不只索引。
2. **垃圾标签过滤放宽**：kernel recall tags=123 / [""] /
   secret 标签被 judged_str_list 静默丢弃，过滤变无过滤照召回。
   现 `judged_recall_tags` 任一垃圾项整过滤 fail-closed 空召回；
   空容器仍是合法无约束，影子标签照常匹配。
3. **scope_filter 篡改崩**：篡改 expires/created（str）、非
   entry 行、naive/aware 混比直接 TypeError 崩整面；巨大
   min_age 让 now-age OverflowError；evil timedelta 子类照骑。
   现 exact entry/timedelta、判定时刻、年龄钳制、未来 created
   不胜出、垃圾行跳过、有界扫描。
4. **episodic/working 影子召回**：evil str query 的 lower()
   钩子造假命中、巨大 query 无界 tokenize；working search
   `ＧＰＵ` 够不着 GPU 内容。现 exact 有界 query、recall_fold
   双面匹配。get_all_lessons 500 条空 lesson 前缀藏掉真 lesson
   （judged_str_list 只扫 cap 原始行），现权威有界扫 10000
   收集 cap 有效行；跨 episode 影子重复 lesson 只计一。
5. **meta 准确率造假**：篡改计数 5/2 读 recall_accuracy=2.5、
   字符串计数崩、"false"/1 照记尝试。现 exact bool 才记、
   计数判定钳制、准确率永在 [0,1] 不崩。

## 验证

守卫 `tests/test_recall_check_b_20261228.py` 先红 5 后绿 5。
窄回归与 ruff 结果见 journal（`--noconftest` 高载标注，
终态以 CI 为准）。tests 零删除。

## 残留/部署注意

- 存量坏行读面跳过，不回写不删（Hughes 已批删，须备份+
  清单+CI 绿轮，本线未删数据）。
- 影子 scope/tier/type/outcome 拼写今后召回同一条目；
  垃圾/空/secret 标签过滤今后空召回（旧口径放宽无过滤）；
  负年龄/evil timedelta/负 max_access_count 今后空结果；
  meta 非 exact bool 不再记尝试。
- 未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、
  真 mem0/Graphiti 后端、真账号。
