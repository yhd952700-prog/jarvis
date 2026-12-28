# BUDGET-CHECK-H-20261227

预算残留影子/隐形/一致性形状；首批/a-g 已判定面未重做，探针只临时目录先实证。判定仍归唯一权威 `src/common/budget_value.py`（影子折叠委托 `principal_names.shadow_fold_text`，填充/同形/拆分 secret 委托 `path_value`，影子字段委托 `audit_value._shadow_fields`）。

## 真缺陷与修复
1. 影子身份分裂：全角/NBSP/多空格是第二 task/agent/space 身份，混排同形、填充/非字符、纯标点/纯组合标记、保留拼写（role:/principal:/human:/global_legacy/__unassigned__ 含影子）、分隔拆分 secret 照作 id。现 NFKC+Zs 折叠+空白收敛一身份，上述拒绝；café/★/Москва 保留。period 影子拼写读真值。
2. 文本骑行：全角第二拼写、填充、纯标点、分隔拆分 secret 照进 reason/display。现规范一拼写并拒绝上述形状，空 reason 旧契约保留。
3. 影子字段/键：影子 accepted 藏真值、exact+影子冲突静默单边；verdict 快照影子重复键双行、填充/纯标点键、拆分 secret、1e308/inf float 照骑。现影子字段同判、冲突 fail-closed，快照键规范化去重、float 有界有限。
4. -0.0 一致性：amount/decoded/cost/release/stored/verdict/row 非规范。现归一 0.0。
5. release row：影子字段藏真行、假时间戳（banana/9999-99-99）照呈现、granted 晚于 expires 照骑。现影子字段同判、冲突拒行、真 ISO 时间戳才呈现、granted 不晚于 expires。
6. 前缀遮蔽：1000 垃圾 release 行遮住真实行（stored extra 与调用方 clean/active 同）。现有界扫描 100000 越过垃圾，输出/判定上限 1000 不变；stored 影子字段同判、冲突 fail-closed 读零。
7. backup 路径：全角保留名/填充/纯标点后缀照作自有备份。现影子形状拒绝。

## 验证
守卫 `tests/test_budget_check_h_20261227.py` 先红 7 后绿 7。窄回归见 journal（--noconftest 高载标注，终态以 CI 为准）；ruff F,E9；premerge 见 journal；tests 零删除。

残留：存量坏行读面清洗/拒绝不回写不删（Hughes 已批删，须备份+清单+CI 绿轮，本线未删数据）。部署注意：全角身份今后规范化为一身份，保留/纯标点/同形 id 拒绝，假时间戳 release 行拒绝。如实未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真模型结算。
