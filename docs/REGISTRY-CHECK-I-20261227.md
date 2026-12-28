# REGISTRY-CHECK-I 20261227

登记残留面续批 i：唯一权威 `src/common/registry_value.py` 本体
exact/secret/影子/无界形状。registry a–h（version/migration/
registry_fields/egress 条目/网关模型表/扩展表/src/models/registry）
已判定面未重做，探针只临时目录先实证全中。

## 真缺陷与修复

1. **身份影子/evil/secret**：str 子类 `strip()` 把垃圾造 `admin`，
   secret（含空格拆分）、bidi/CGJ/变体选择符/tag/非字符、纯组合
   标记照进注册名/错误码，NFD/NFC 与 NBSP/表意空格拼写是两个
   影子身份。现 exact str、NFC、Zs 折叠+空格收敛、隐形/secret
   拒绝、须可见实质；ZWNJ/ZWJ 合法人名保留。
2. **正文 secret/bidi 骑行**：summary/message_template/description
   的 secret/bidi/CGJ 照存照呈现。现 exact str、NFC、secret
   （含拆分）/bidi/非字符拒绝；多行模板与 emoji 变体选择符保留。
3. **timestamp/http 钩子与巨数**：`float(10**400)` 裸崩、evil int
   子类照读、9999 年戳钉死行永鲜、-0.0 非规范。现 exact 数值、
   巨 int 拒绝、未来（>now+300s）拒绝、-0.0 归一；http 状态
   只认 exact int。
4. **egress 主机数字垃圾**：`999.999.999.999`/`1.2.3.4.5`/
   `4294967296`/`0xzz` 当 DNS 名照过，阿拉伯数字端口照解析，
   NBSP 边缘影子拼写照收。现数字主机委托 discovery
   `numeric_host_ok` 唯一判定，端口只认 ASCII 数字，`cafe`/
   `deadbeef` 裸 hex 标签合法保留。egress 文本同身份判定。
5. **disclosed 路径别名/重复**：`CON.txt`/ADS 冒号/盘符/尾空格
   段照收，`./a` 与 `a` 双披露。现逐段委托 path
   `alias_component_or_none`，规范重复去重保序（生产者拼组
   重复合法），反斜杠/绝对/冒号拒绝。
6. **verdict/params evil 键钩子**：evil str 子类键 eq 钩子崩出
   判定，merge `item_count=10**30` 照收，token 集 evil int
   钩子、num-fact 巨 int `math.isfinite` 崩。现 exact 键集
   判定（钩子永不跑）、计数/token 有界 exact、巨 int 拒绝。

## 验证

守卫 `tests/test_registry_check_i_20261227.py` 先红 6 后绿
6 passed；窄回归 registry 既有批次+本批 35 passed，调用方
definition/errorcode/error/egress/migration/version 44 passed
（`--noconftest` 高载标注，终态以 CI 为准）；ruff F,E9 净；
tests 零删除。

残留：存量坏行读面清洗/拒绝不回写不删（Hughes 已批删，须
备份+清单+CI 绿轮，本线未删数据）。如实未验：CI 终态、全量
conftest、常驻旧树、Windows 真机、真账号。
