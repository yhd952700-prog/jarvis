# HISTORY-CHECK-B 2026-12-28 历史核查续批 b

首批 history-check（20261226）被拦停未做；chat/audit/ledger/todo 与
health/shell/artifact/evolution/event/feedback/context/probation 已判定面
不重做。本批残留历史面，判定归唯一权威 `src/common/history_value.py`，
委托 principal_names（保留/命名空间/影子折叠）、path_value（Windows 茎）、
session_value + grant 分隔拆 secret、org_value 影子字形、trace_value
action input，不另立副本。24 家嘲讽常开，本批还账点：历史换个拼写就是
第二份、secret 还能从历史呈现骑行、授权路径历史扫描无界。

## 真缺陷与修复（探针先实证）
1. CLI 健康历史：secret/未来 2999/垃圾时间戳、命名空间/保留/Windows/
   影子重复（db/DB/全角）组件、secret 状态值、分隔拆 secret/PUA/bidi
   组件、5000 组件无界、evil 子类照收照呈；篡改 `_history` 垃圾行
   get_history 崩。现写面拒绝、读面清洗、组件封顶 256、时间戳封顶
   未来 7 天 skew；café/中文组件保留。
2. ReAct action_history 第二判定面：action/input/observation secret+
   分隔拆+bidi/PUA 原样回吐（to_dict 已判定）；篡改 steps 崩；无界。
   现 judged rows、exact enum、封顶 1000 行；trace judged_text/input/
   metadata 同病 secret 呈现一并判定（掩码 `[redacted]`）。
3. Reflection score/journal：-0.0/nan/1e308/5.0/-3.0/True 分数原样、
   journal/critique to_dict secret summary/strengths 原样、篡改 journal
   崩、evil int iteration 崩。现 score 只认 [0,1] 有限、-0.0 归一、
   呈现判定、exact phase/iteration。
4. `_history_token_count` 授权路径：evil dict get 崩（声称永不抛）、
   裸字符串按字符计、dict 按键计、200k 条扫描约 21 秒。现 exact
   list/tuple、封顶最新 10000 条、evil 子类文本 unbound 读仍计数
   不低估配额。
5. Shell history_clean：secret/分隔拆 secret 命令行照呈（terminal
   历史已掩码第二面）、evil list 迭代崩、50 万行全扫。现掩码、
   exact list/tuple、扫描封顶最新 4000 行。

## 验证
守卫 `tests/test_history_check_b_20261228.py` 6 passed（探针先红实证）。
窄回归见 JOURNAL-history-check-b-20261228.md（`--noconftest` 高载标注，
终态以 CI 为准）。

残留：存量坏行读面清洗/丢弃，不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。部署注意：命名空间/别名/影子组件、未来/垃圾
时间戳健康历史今后拒绝，存量此类行读面跳过；secret 历史文本今后
读 None/掩码。未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、
真账号。
