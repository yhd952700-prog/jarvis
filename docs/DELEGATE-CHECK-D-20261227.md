# DELEGATE-CHECK-D 20261227 委派核查续批 d

范围：委派残留影子/隐形/一致性形状。delegate 首批/b/c、chain-b
已判定面不重做。判定仍归唯一权威 `src/common/delegate_value.py`
（principal 委托 chain `judged_id`、词表影子折叠委托
`principal_names.shadow_fold_text`、trust 委托 gateway
`trust_unit`、params 委托 failure params，不另立副本）。

## 真缺陷与修复

1. **影子身份分裂**：全角 principal/space/action/capability 是规范
   身份旁的第二身份，混排同形、保留拼写（`role:`/`principal:`/
   `human:`/`global_legacy`/`__unassigned__` 含影子）、纯标点照作
   主体。现 NFKC 一身份、单 token，同形/保留/无实质拒绝；
   café/★ 保留，exact `*` 通配 action/capability 保留。
2. **影子词表藏真值**：全角/零宽 status/role/danger_kind 读垃圾，
   finish 影子 completed 被记 failed。现影子折叠读真值；
   纯标点标题拒绝（须字母/数字/符号实质）。
3. **数值崩/越界/钉鲜**：巨 int timeout/timestamp 崩 `float()`，
   evil int 子类钩子崩步数/超时/时间/trust，未来时间戳钉鲜，
   trust 999/-5 照收，-0.0 非规范。现 exact 数值有界判定，
   未来（>now+300s）拒绝，trust 限 [0,1]，-0.0 归一。
4. **params 骑行/别名**：secret 命名键照进执行载荷，嵌套 dict
   别名可回填。现有界深拷贝、secret 键丢弃，超深/超量整份
   拒绝不静默截断改写。
5. **capabilities 无界**：任意容器全量 O(n^2) 扫描挂死，影子
   重复双行。现 exact 容器、扫描有界 10000、输出封 1000、
   规范去重。
6. **记录一致性**：finished 早于 created 照存。现拒绝。

## 验证

守卫 `tests/test_delegate_check_d_20261227.py` 先红 5 后绿 5；
窄回归 delegate 四批 + network_gateway + chain-b 36 passed，
team/dispatch 相关 25 passed + 4 红为稀疏树缺 `error_types`
（stash 基线同红实证），`--noconftest` 高载标注，终态以 CI
为准；ruff F,E9 净；tests 零删除。

残留：存量坏行读面清洗不回写不删（Hughes 已批删，须备份+
清单+CI 绿轮，本线未删数据）。部署注意：保留/纯标点主体
今后拒绝，params secret 命名键丢弃、超深整份拒绝，未来
时间戳拒绝。如实未验：CI 终态、全量 conftest、常驻旧树、
Windows 真机、真账号派活。
