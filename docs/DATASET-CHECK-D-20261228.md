# DATASET-CHECK-D 20261228

范围：datasets 残留新形状（首批/b/c 已判定面未重做）；探针
只临时目录先实证全中。判定仍归唯一权威
`src/common/data_value.py`（PII 委托 redaction
`pii_violations`、实体委托 grant、变体委托 catalog，不另立
副本）。24 家嘲讽常开到变态真狠，本批还账点：样本额外载荷
照读干净、属性影子藏 secret、PII 标注文本照进训练、反馈 id
垃圾照转换、同形标签第二类。

真缺陷与修复：
1. 样本额外载荷：`api_key`/`error` 额外属性旁判定字段照
   读干净行（反馈 c 的样本面同类）。现确切键集。
2. 属性影子：类 property 读干净、存值 secret 留在实例字典
   照过。现判定存值不走 getattr（样本与反馈对象同）。
3. PII 标注文本：身份证/手机号/银行卡/取件码/voter id/
   email 标注值照进训练文本，脱敏面早已掩码。现委托
   `pii_violations` 拒绝；格式散文与已脱敏占位保留。
4. 反馈 id 字段：secret/容器/注入 id 旁判定五字段照转换
   干净，构造面早已拒绝。现转换面同判确切有界单行身份
   文本，task/workflow/agent 的 None 保留。
5. 标签同形/ZWJ：Cyrillic/Greek 同形混 Latin（аlice 旁
   alice）、字母间 ZWJ/ZWNJ 分裂一类。现拒绝；纯脚本/
   café/中文标签与 emoji ZWJ 保留。

验证：守卫 `tests/test_dataset_check_d_20261228.py` 先红 5
后绿 5；窄回归 dataset d/c/b/首批+sample-c+data+
distill-d+exam-e+score 三批 54 passed / 7 红（distill-d
1 + feedback kernel 6，基线同红实证：还原基线 data_value
复跑同 7 红，稀疏树 sidecar 基线，非本批引入；
`--noconftest` 高载标注，终态以 CI 为准）；ruff F,E9 净；
premerge 脚本不在稀疏树未跑如实；tests 零删除。
残留：存量坏行读面跳过不回写不删（Hughes 已批删，须
备份+清单+CI 绿轮，本线未删数据）；空样本/纯标点文本是
既有契约，未自创最少内容门槛。部署注意：带额外属性的
样本、PII 标注训练文本、垃圾反馈 id、同形/ZWJ 标签今后
拒绝。未验：CI 终态、全量 conftest、常驻旧树、Windows
真机、真训练管线。
