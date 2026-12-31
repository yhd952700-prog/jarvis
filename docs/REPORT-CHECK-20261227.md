# REPORT-CHECK 20261227

Scope: report residual surfaces not already judged — employee
KPI report + agent status, stored SEO report listing.
Boot/death (observe), data/intel/artifact/eval (TS cores),
compliance, backup, digest/summary already judged, not redone.

Sole authority: `src/common/report_value.py`.

True defects fixed:
1. KPI garbage counts (str/neg/NaN/inf/bool/container) crashed
   the report or rode negative counts; now judged counts,
   garbage reads 0, rate derived from judged counts.
2. Container employee name / agent type / agent_types rode
   into the report (secret-bearing); now bounded text only.
3. Inf latency rode as avg_latency_ms; now finite-only, else 0.
4. Garbage agents/tasks registries crashed reporting; now
   mapping-judged, garbage task rows never count pending/running.
5. Agent status garbage status/current_task crashed/rode;
   now judged text/counts.
6. SEO list_reports crashed on a non-dict stored row and rode
   unknown fields/containers; now whitelist-cleaned rows
   (id/space/engine/title/word_count/score/issues), garbage
   score/word_count read 0, other spaces excluded.

Guards: tests/test_report_check_20261227.py red 5 -> green 6.
Regression: seo-structure 4 passed; employee kpi test red is
pre-existing local env (missing error_types in embedding
import, unrelated to this diff), --noconftest under load,
CI terminal decides. Stored bad rows cleaned on read, not
rewritten (deletion awaits Hughes approval).

## 续批 b (20261227)
范围: 双引擎报表契约残留面 data/intel/artifact/usage 全面 + eval client/sidecar 残留; 首批 KPI/SEO、ops-token 已判定面未重做, TS 判定不动, 探针先实证.
真缺陷: 容器/十万字 space str() repr(含 secret)进 IPC 信封; unhashable method 崩、未知 method 回吐、裸串 params 崩、secret 键 params 原样进请求; 非映射 response/error 崩 unwrap、容器 error name/message/params repr 回吐; transport/sidecar 异常原文(含 secret)回吐、垃圾信封触达 sidecar、非映射 outcome 崩.
修复: 判定扩唯一权威 src/common/report_value.py judged_report_space/method/params/report_error_parts 委托 failure_value; 四契约 envelope/build/unwrap/client/sidecar 全判定 fail-closed, 垃圾零触达 sidecar, typed refusal 不变; eval 异常只留类型名、sidecar method/params 判定.
验证: 守卫 tests/test_report_check_b_20261227.py 先红 17 后绿 17 (--noconftest 高载标注); dual report 回归稀疏树缺 src.ai/src.intel/sidecar 既有环境红, 终态 CI 为准.
残留: 存量坏行不回写不删(Hughes 已批删, 备份+清单+CI 绿轮). 未验: CI 终态/全量 conftest/常驻旧树/真 sidecar/Windows 真机.

## 续批 c (20261227)
范围: data report_render 入参（space/title/fmt/columns/rows）与 verdict 回填（action/source/fmt_class/prefixes/summary）；首批 KPI/SEO、b 双引擎信封已判定不重做, 探针只临时目录.
真缺陷: 容器 title/space str() repr(含 secret)进报表、fmt/column 容器崩、title 换行注入标题、space 换行照收; verdict 非 dict 崩、容器 action/source secret 回吐、fmt_class 容器静默跌穿、prefixes 短崩 StopIteration/裸串逐字全前缀、summary 容器 count 骑行/容器 fact 崩.
修复: 判定扩唯一权威 src/common/report_value.py judged_report_title/columns/fmt/verdict、judged_csv_prefixes、judged_summary_agg; 入参 exact 判定 fail-closed, verdict 只认 TS 真 action 形状, prefixes exact bool 等长, summary count 与行数一致且 fact 有限/特殊值真形状; 死代码 _float_value 删除.
验证: 守卫 tests/test_report_check_c_20261227.py 先红 6 后绿 7; 回归 report a/b/c+csv 37 passed、data_ops report 3 passed (--noconftest 高载标注, 终态 CI 为准); ruff F,E9 净.
残留: 存量坏行不回写不删(Hughes 已批删, 备份+清单+CI 绿轮). 未验: CI 终态/全量 conftest/常驻旧树/真 sidecar/Windows 真机/真账号.

## 续批 d (20261227)
范围: report_value 本体 exact 形状、intel 报表写文件/默认路径/表格/状态码/plan 回填、eval 报表 verdict 回填; 首批 KPI/SEO、b 双引擎信封、c report_render 已判定不重做, 探针只临时目录先实证全中.
真缺陷: evil str 子类 strip 返回 secret 作判定文本/映射键、columns 无界 100000 且空/重复照收、summary special evil-eq 冒充 nan、SEO 行 evil space/id; intel 表格管道/换行注入且容器 repr(含 secret)骑行、status/gap evil-eq 冒充 fetched/existing、label/pick 下标 -1 回绕选错、write_report 跟随 symlink 覆盖目标、default_report_path stamp ../ 穿越出 reports 目录且 take 篡改任意切、plan counts/indices/unfetched 篡改选错行或崩; eval verdict healthy="false" 读健康、code=-1 回绕/code=999 崩、容器 count/total 崩、NaN/9 率与负 total 骑行、非 dict/top_failures 垃圾崩、额外 secret 键骑行.
修复: 判定扩唯一权威 src/common/report_value.py exact 类型全线 + judged_report_indices + judged_eval_report (exact 键集/计数率/代码界内唯一/总量对账); intel 表格 exact 标量折叠转义、状态码 exact、label/pick 界内、write_report 走 atomic_write 唯一权威不跟随 symlink、stamp 只留字母数字且 take 判定、plan counts/indices/unfetched 与 staged 对账 fail-closed; eval 适配 verdict 判定后才解码, 垃圾中性 RuntimeError 零回吐.
验证: 守卫 tests/test_report_check_d_20261227.py 先红 4 后绿 4; 窄回归 report a/b/c/d+dual intel/eval+ai eval_report 53 passed (--noconftest 高载标注, 终态 CI 为准); ruff F,E9 净.
残留: 存量坏行不回写不删(Hughes 已批删, 备份+清单+CI 绿轮). 未验: CI 终态/全量 conftest/常驻旧树/Windows 真机/真账号.

## 续批 e (20261227)
范围: report_value 本体 secret/unsafe/无界残留、verdict/summary 一致性、report_render 单元格面; a-d 已判定不重做, 探针只临时目录先实证全中.
真缺陷: secret/bidi 文本/标题/列名/SEO 字段/映射键原样上屏、巨填充 strip/fold 无界扫描; 巨 int 崩 latency/score/summary/eval float 转换; verdict 额外 secret 键骑行且别名回填、source secret 照收; summary sum/avg/min/max 不对账照收; indices 20 万无界; 单元格 evil int/float __str__ 与任意 isoformat 钩子骑 secret、巨 int 崩 str、secret/bidi 单元格原样渲染、_num_fact 巨 int 崩.
修复: 判定仍归唯一权威 src/common/report_value.py (secret 形委托 session_value.secret_shaped_text): 文本原始长度先判+secret/unsafe 拒绝、_bounded_float 巨 int 先判、verdict 只认已知键集+source 判定+拷贝、summary 有限时 min<=avg<=max 且 sum=avg*count 对账、indices 封顶 100000、新增 judged_report_cell exact 标量/日期判定; report_render 单元格消费判定、容器走既有 export 清洗、_num_fact 巨 int 中性 OverflowError 走既有 summary probe.
验证: 守卫 tests/test_report_check_e_20261227.py 先红 4 后绿 4; 窄回归 report a/b/c/d/e 38 passed (--noconftest 高载标注, 终态 CI 为准); ruff F,E9 净.
残留: 存量坏行不回写不删(Hughes 已批删, 备份+清单+CI 绿轮). 未验: CI 终态/全量 conftest/常驻旧树/真 sidecar/Windows 真机/真账号.

## 续批 f (20261227)
范围: 报告残留影子/隐形/一致性形状; a-e 已判定不重做, 探针只临时目录先实证全中.
真缺陷: 全角/NBSP/多空格文本/标题/列名/映射键是第二身份双行、混排同形/填充字/非字符/纯标点照作标签、分隔拆分 secret 绕 exact 扫描; 影子字段 (verdict/SEO/summary/eval) 被忽略藏真值、evil 键 eq 钩子运行; 垃圾前缀遮蔽真实 list/mapping/issues 行; -0.0 非规范呈现.
修复: 判定仍归唯一权威 src/common/report_value.py (影子折叠委托 principal_names.shadow_fold_text, 填充/非字符与拆分 secret 与影子字段委托 audit_value): 文本 NFKC+Zs 折叠+空白收敛一身份、同形/填充/非字符/纯标点/拆分 secret 拒绝 (纯非拉丁/café/★ 保留), list/mapping/issues 有界扫描越过垃圾前缀且规范去重首行胜, fmt/verdict action 影子词读真值, verdict/SEO/summary/eval 影子字段读真值且 exact+影子冲突/evil 键/未知键拒绝, -0.0 归一 0.0. 批内修正: summary special=None 真形保留、列名换行仍拒绝、eval 未知键仍拒绝.
验证: 守卫 tests/test_report_check_f_20261227.py 先红 4 后绿 4; 窄回归 report a-f 42 passed (--noconftest 高载标注, 终态 CI 为准); ruff F,E9 净; tests 零删除.
残留: 存量坏行读面清洗不回写不删 (Hughes 已批删, 备份+清单+CI 绿轮). 未验: CI 终态/全量 conftest/常驻旧树/Windows 真机/真账号.
