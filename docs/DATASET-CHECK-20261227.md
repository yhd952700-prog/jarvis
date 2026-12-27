# DATASET-CHECK 20261227

范围：datasets 残留面（data-check 已判定 Sample/Service/
Builder 形状未重做）；export/distill、transform、eval
已判定面未重做，探针先实证。

真缺陷：孤代理/DEL/C1 控制符文本照收（下游编码崩）、
created_at 垃圾时间照收、nil UUID 冒充身份、evil
feedback/repository/篡改表 property 崩且 secret 回吐、
构建服务篡改后 AttributeError、自定义服务失败 secret
回吐、篡改行非规范字段（大写 id/int 质量分）原样读出、
删字段静默读 dataclass 默认值。

修复：判定扩唯一权威 `src/common/data_value.py`
（`sample_fields_or_none` 实例字典判定、ISO 时间判定、
nil UUID 拒绝）；服务 `add_many` 整批原子（判全+批内/
存量重复预检后落库）、篡改表规范化 plain dict、读面
规范化；构建服务 build 时重判定、失败中性零回吐。
存量坏行读面跳过/规范化不回写不删（Hughes 已批删，
须备份+清单+CI 绿轮）。

验证：守卫先红 4 后绿 5；回归 phase4+data-check+
dataset-check 23 passed（--noconftest 高载标注，终态
CI 为准）；ruff F,E9 净。未验：CI 终态、全量 conftest、
常驻旧树、Windows 真机、真训练管线。
