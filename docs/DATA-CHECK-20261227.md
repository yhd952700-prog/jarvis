# DATA-CHECK 20261227

范围：datasets 残留面（DatasetSample/Service/Builder）；
data_report/market_intel 双引擎判定、database/metadata
已判定面未重做，探针先实证。

真缺陷：容器/secret 字段原样存、NaN/bool/字符串质量分、
无界文本、非 UUID id 裸崩、重复 id 静默覆盖、裸串
feedback 逐字拆、缺属性裸崩、篡改样本表崩读面、坏批
部分落库。

修复：判定唯一权威 `src/common/data_value.py`；模型构造
判定、服务重复拒绝+篡改行跳过、构建整批先判定后落库
（原子）、repository 形状判定中性报错。存量坏行读面
跳过不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）。

验证：守卫先红 6 后绿 6；回归 phase4+data_ops+
data_retention 35 passed（--noconftest 高载标注，终态
CI 为准）；ruff F,E9 净。未验：CI 终态、全量 conftest、
常驻旧树、Windows 真机、真训练管线。
