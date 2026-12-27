# SAMPLE-CHECK 20261227

范围：dataset sample 残留面（data-check/dataset-check 已判定
Sample/Service/Builder 形状未重做）；探针先实证。

真缺陷：自定义 duck-typed 服务假成功/改样本表/部分落库
后失败且 ValueError secret 原样回吐、子类服务假成功；
add_many 无批上限（反馈路有 10000 封顶）；子类样本可绕
判定存储；存活对象——调用方事后篡改原样本使存量行消失、
篡改返回行毒化存量表。

修复：判定扩唯一权威 `src/common/data_value.py`
（`sample_batch_or_none`）；服务只认精确 DatasetSample、
存判定副本、读面返回判定副本；构建器只认精确
DatasetService（构造与构建时重判定），自定义/子类服务
拒绝，假成功与部分落库面删除。存量坏行读面跳过不回写
不删（Hughes 已批删，须备份+清单+CI 绿轮）。

验证：守卫先红 4 后绿 5；回归 sample+data+dataset+
phase4 28 passed（--noconftest 高载标注，终态 CI 为准）；
ruff F,E9 净。未验：CI 终态、全量 conftest、常驻旧树、
Windows 真机、真训练管线。
