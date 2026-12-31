# KEY-CHECK-D 20261227 密钥影子/隐形残留

范围：integrity key/tag/path 残留影子形状；key a（过期/吊销）、
b（弱密钥/容器）、c（限额表）已判定面未重做。判定仍归唯一权威
`src/common/key_value.py`，隐形委托 audit、路径段委托 path_value。

真缺陷（探针临时目录实证）：evil str 子类 strip 钩子崩密钥/标签判定、
NBSP/填充/bidi/空格照进密钥材料、填充/bidi 标签读 tagged、
CON/ADS/全角分隔符/填充/尾空格路径照收（Windows 读另一文件）。

修复：exact 类型钩子不跑、密钥/标签隐形与内嵌空白拒绝（密钥字节
不折叠只拒绝）、路径逐段 Windows 别名判定（驱动/锚段保留）。

验证：守卫先红 4 后绿 5；窄回归 key 三批 10 红为 stash 基线同红
（稀疏树环境，--noconftest 高载标注，终态以 CI 为准）；ruff F,E9 净。
未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真 Key。
存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）。
部署注意：含隐形/空白的存量密钥今后读无效须轮换。
