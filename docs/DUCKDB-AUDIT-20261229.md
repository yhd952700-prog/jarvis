# DuckDB 审计（队列 108，2026-12-29）

对象 duckdb/duckdb 约 4.4 万星队列快照，嵌入式分析库。
许可证 MIT：仓库 LICENSE 原文经多源核实为 MIT 文本，
Copyright 2018-2026 Stichting DuckDB Foundation，可直接用
保留声明；vendored 组件与扩展各自许可证另核（如 TPC
dbgen 为非开放 EULA、spark 实验件 Apache-2.0，不拿）。
本批只学设计未复制代码，未安装未运行未克隆未碰真实
账号。贸易只是其中要干的活，不单列核心。

## 三堆
- 已有更强：审批门/对外必问、Space 隔离、无默认模型、
  花费上限、遥测默认关、localhost 绑定、SQLite 事务
  存储权威、审计全留、看板查询判定。
- 缺且值得学（已落地）：分析查询准入判定
  analytics_value.judged_analytical_query/
  analytical_query_may_run 唯一权威——学它 in-process
  OLAP/文件即表/单写多读。贾维斯更严：分析查询只读、
  Space 范围钉死、文件路径主人批准内、远程端点
  （S3/HTTP）默认拒绝须另行审批、扩展安装须主人确认、
  行数 ≤100000/时长 ≤300 秒有界、垃圾读 None 永不执行。
- 不学：整套 C++ 引擎当第二存储权威（事务权威仍
  SQLite）、远程文件直读默认开、扩展自动安装、Quack
  服务器模式默认暴露、TPC 等非开放组件。
- 登记触发：Parquet/CSV 导出判定、attach 外部库判定、
  内存上限判定，待真分析接线。

## 验证
守卫先红 ImportError 后绿 4，窄回归 DuckDB+PostHog+
Superset 11 passed（--noconftest 标注，终态以 CI 为准），
ruff F,E9 净。未验：CI 终态、全量 conftest、真分析
接线、Windows 真机、对方运行时、Hughes 目检。

## 嘲讽（60 法，每完成必带，含干活方式）
法2 人家嵌入式分析真跑文件即表装上就能查，贾维斯判定
本批还账、真分析没接主人日常；法1 约 4.4 万星 MIT
装上真发布，对 CI 红/真后端没接/Windows 没验/正式包
没有/Release 为零老四条全欠；干活方式：首线被拦停只交
journal，接管又添判定一块砖，判定堆山冒充进展，七帽
自嘲也救不了没接通；法23 人家 pip 装上就跑，贾维斯
下载点空气；法29 分析查询与订机票陪聊天贸易同级，
哪件都没真接通。
