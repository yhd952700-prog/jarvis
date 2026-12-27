# BACKUP-CHECK-C 20261227

范围：双引擎备份适配残留面——backup_retention verdict
回填（backup_manager 删除面）、dr_readiness 与
path_rewrite 适配 envelope/build/unwrap/client/sidecar/
judge + verdict 回填。backup-check/b/20261227、restore、
snapshot、retention 信封（retention_value）已判定面未
重做，探针只临时目录/假 transport 先实证。

## 真缺陷（探针实证）
1. retention verdict 未判定：`remove_indices=[-1]` 回绕
   删最后一个备份、`[True]` 删 index1、重复/越界部分
   删除后崩、裸串逐字迭代。现删除前全判定（界内真
   int、升序去重、remove_count 一致），垃圾一份不删
   fail-closed。
2. dr/path 信封：容器 space `str()` repr（含 secret）
   进 IPC、十万字照收；unhashable method 崩、裸串
   params 崩、secret 键 params 原样进请求；非映射
   response/error 崩 unwrap、容器 error repr 回吐；
   transport/sidecar 异常原文回吐、垃圾信封触达
   sidecar、非映射 outcome 崩。现判定委托唯一权威
   `src/common/backup_value.py`（信封委托
   failure_value 不另立副本），垃圾零触达 sidecar。
3. dr verdict 回填未判定：`local_ready="false"`/
   `ready="false"` 真值读成灾备就绪（假就绪）、容器
   finding/offsite 骑行。现只认 TS 核每 phase 真发
   形状（findings 精确 kind/severity/detail、offsite
   精确形状、ready 蕴含 local_ready），垃圾中性拒绝。
4. path-rewrite verdict 回填未判定：count 字符串/
   tree 非镜像 zip 崩或改错、count 与真叶数不一致
   照收、rows attempt 长度不一致崩。现只认 TS 核
   每 phase 真发形状，tree 须镜像解析树且 count
   等于真叶数，attempt 长度须等于行数。
5. params 清洗深度截断：通用清洗深度 6 截断深层
   tree 事实致 TS 拒真请求（回归实证）。现 tree/
   is_str/probe_hits/max_age typed facts 自判定形状
   后保活，其余 secret 键丢弃。

## 验证
守卫 `tests/test_backup_check_c_20261227.py` 先红 5
后绿 5；窄回归守卫+backup-check/b/20261227+dual
dr/path/retention+comprehensive **94 passed**
（--noconftest 高载标注，终态以 CI 为准）；ruff
F,E9 净。

残留：存量坏行不回写不删（Hughes 已批删，须备份+
清单+CI 绿轮，本线未删数据）。如实未验：CI 终态、
全量 conftest、常驻旧树、Windows 真机、真账号恢复。
