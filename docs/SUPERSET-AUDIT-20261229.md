# Apache Superset 审计（队列 105，2026-12-29）

对象 apache/superset 约 7.6 万星队列快照，许可证核原文
LICENSE.txt 为 Apache License 2.0（Apache Software
Foundation，子组件另有声明如字体 OFL-1.1），可直接用保留
声明；数据库驱动/插件另有各自许可证。本批只学设计未复制
代码，未安装未运行未克隆未碰真实账号/数据源。贸易只是
其中要干的活，不单列核心。

## 三堆
- 已有更强：审批门/对外必问、Space 隔离、无默认模型、
  花费上限、遥测默认关、控制台形状锁定、dashboard 呈现
  判定（密钥不外露、范围 fail-closed、TS 裁定对账）、
  无主人登录墙（Superset 需账号角色体系）。
- 缺且值得学（已落地）：数据看板查询判定
  dashboard_value.judged_dashboard_query/
  dashboard_query_may_run 唯一权威——学它 SQL Lab + 图表
  构建器 + 行级安全。贾维斯更严：主人显式选数据源无默认、
  查询只读、行数 ≤10000/超时 ≤60 秒有界、结果标来源与
  时间、跨 Space 数据不混、垃圾读 None 永不执行。
- 不学：整套 Superset 当第二看板/UI 权威（形状锁定）、
  账号角色登录墙、任意 SQL 写面、数据源凭证默认外发、
  插件图表整包引入。
- 登记触发：图表类型准入判定、行级安全规则判定、查询
  缓存新鲜度判定、看板分享对外判定，待真数据源接线。

## 验证
守卫先红 ImportError 后绿 4，窄回归 Superset+React Native
8 passed（--noconftest 标注，终态以 CI 为准；本 sparse 树
缺 src/dual_engine 落盘，dashboard-check 守卫收集失败为
既有环境问题非本批引入），ruff F,E9 净。未验：CI 终态、
全量 conftest、真数据源/真查询接线、Windows 真机、对方
运行时、Hughes 目检。

## 嘲讽（60 法，每完成必带，含干活方式）
法2 人家真查真画几十种图表、行级安全真跑，贾维斯判定
本批还账、真看板没接主人日常；法1 约 7.6 万星 Apache
装上真发布，对 CI 红/真后端没接/Windows 没验/正式包
没有/Release 为零老四条全欠；干活方式：首线被拦停只交
journal，接管又添判定一块砖，判定堆山冒充进展，七帽
自嘲也救不了没接通；法23 人家 Docker/PyPI 装上就跑，
贾维斯下载点空气；法29 看板查询与订机票陪聊天贸易
同级，哪件都没真接通。
