# ARTIFACT-CHECK 2026-12-27（产物核查）

范围：产物残留面——报表 verdict 回填（latest/usage/cleanup）、
CLI verdict 回填、artifacts-CLI 适配信封/unwrap/transport；
20261226 artifact-check 被拦未做，index-check/index-check-b
产物索引写面/verify/主键碰撞/对账、report-check-b 报表信封
已判定面不重做。判定唯一权威新增
`src/common/artifact_value.py`，信封/错误部件委托
report_value，不另立副本。TS 核心仍是判定权威，Python 只判
回填形状与 staged facts 对账。

## 真缺陷与修复

1. **latest 回填未判定**：index=-1 回绕选错产物、999 崩、
   重复/bool/str/裸串照收、额外 secret 键骑行。现 exact
   `{indices}` 唯一界内，垃圾中性 fail-closed；裸串/垃圾
   records 不再逐字迭代。
2. **usage 回填照信**：负 total、index/missing 999、容器
   total 崩、dir/largest -1 崩。现与 staged facts 对账
   （index_records、存在数/字节、missing、目录和、largest
   唯一界内且全存在），top 只认 exact int。
3. **cleanup 回填照信**：kind secret 回吐、outcome 垃圾读
   已取消、files/versions 999、latest_status/size secret
   骑行、keep_index -1 崩、空 indices 假建议。现四类 exact
   键集、indices 非空唯一且为 staged latest 行、计数与
   indices 对账、outcome/status 白名单。
4. **状态呈现骑行**：status_label 未知/容器状态原文上屏；
   verification exists="false" 真值、容器 status 骑行。现
   状态白名单读未知、exists 只认真 bool 且与状态一致。
5. **CLI verdict 篡改分发**：lookup 篡改可调 index.close、
   command/fields secret 崩回吐、latest_only="false"、
   非 dict verdict 崩、handler 可换命令。现每 phase exact
   形状，by_key/row_fields 只认本 kind 定版，handler 须与
   probed eq 事实一致，history_count 界内。
6. **CLI 适配信封未判定**：容器 space repr 成信封、method
   回吐/不可哈希崩、secret params 进 IPC、unwrap 非 mapping
   崩/容器错误 repr、transport 异常原文、sidecar 垃圾信封
   照达/malformed outcome KeyError。现委托 report_value
   同口径判定，错误只留类型名/判定部件。

## 验证

守卫 `tests/test_artifact_check_20261227.py` 先红 5 后绿 5；
窄回归守卫+artifact report+dual artifacts-cli/artifact-report
+deliverable-check **27 passed / 1 红**为 tools-venv 缺 rich
既有环境（stash 基线同红，`--noconftest` 高载标注，终态以
CI 为准）；真 TS verdict 合法路全过；ruff F,E9 净。

## 登记残留

- 存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）。
- CI 终态、全量 conftest、常驻旧树、Windows 真机未验。
