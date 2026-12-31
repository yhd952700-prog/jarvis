# CANDIDATE-CHECK-C 20261227 候选核查续批 c
范围：候选残留面——candidate_value 身份/路径判定、auto_pick
候选发现/默认参照扫描与设置写错误面、发现日志；candidate
首批/20261227、pick 已判定面未重做，探针只临时目录先实证
全中。判定扩唯一权威 src/common/candidate_value.py，secret
形态委托 redaction.contains_secret。
真缺陷与修复：
1. secret 形 model_id/model_name 照入池、进 pick reason/响应
   冒充模型身份。现 judged_candidate 拒绝，候选发现/静态
   目录/默认参照构造全走 judged_candidate 同判定。
2. 代理字符/C1 路径照收，设置读/写 UnicodeEncodeError 裸崩。
   现 path_or_none 拒绝，读默认关、写中性 ValueError。
3. 设置写父路径是文件等 OSError 原样回吐调用方路径（含
   secret 形段）。现中性 ValueError 零回吐。
4. 默认参照首行垃圾身份即放弃、回落最贵代理冒充参照，后面
   真默认被忽略；禁用模型 is_default 照作参照（禁用模型不
   参与解析）。现逐行判定跳过垃圾/禁用行，取首个有效默认。
5. 候选发现 profiles 全量物化+无界扫描（20 万垃圾 profile
   全扫）、默认记录无界扫描。现 MAX_SCAN 65536 封顶，
   islice 不物化，超限诚实回落。
6. 发现/默认故障日志 exc_info 原文骑行。现只留异常类型名；
   默认参照注册表价异常整面崩回落，现逐行未知价。
验证：守卫先红 6 后绿 6 passed；窄回归守卫+candidate
20261227+旧守卫+pick+dual model-pick 26 passed
（--noconftest 高载标注，终态 CI；稀疏树前批文件抽临时
目录跑）；ruff F,E9 净。
残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。
未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、
真 provider/账号。
