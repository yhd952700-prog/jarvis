# PICK-CHECK 20261227 选型核查
范围：选型残留面——candidate_value 候选/文本/路径/开关判定、auto_pick
价格事实/候选发现/默认参照、model-hub auto-pick 设置 API 强转；
model-check a/b/c（注册表/envelope/verdict 回填/设置严格解析）未重做，
探针只临时目录先实证全中。判定扩唯一权威 src/common/candidate_value.py。
真缺陷与修复：
1. 设置 API enabled "yes"/1/"on" pydantic 强转开启；写面/存量同病。
   现 API StrictBool、写面只认真 True、存量只认真 True/整数 1。
2. 无 id/name 候选照入池照选（model_id None 假选型）、额外 api_key
   键骑行、price_source 垃圾照收。现 exact dict 白名单、身份必填、
   来源词表。
3. 负价照选最便宜、bool 价读 1.0、容器/NaN/inf/字符串价照进价格
   事实。现 price_or_none exact 有限非负，垃圾读未知价永不报 0。
4. 池 100000 无界、重复候选、evil dict/str 钩子崩 secret 外抛、
   文本 evil 子类保留无界、路径 PathLike 钩子。现池封顶 256 去重、
   exact 类型钩子不跑、文本封顶 200000、路径 exact 有界。
5. 候选发现 evil profile 属性崩整面、静态目录 float() 垃圾价、
   默认参照空 id/name 造假参照、is_default 垃圾旗标。现逐行隔离
   跳过、价格判定、空身份回落最贵参照、存量旗标 exact。
验证：守卫先红 6 后绿 6 passed；窄回归守卫+candidate+model-c+
dual model-pick+savings 41 passed（--noconftest 高载标注，终态 CI）；
ruff F,E9 净。
残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）。
未验：CI 终态、全量 conftest、常驻旧树、Windows、真 provider/账号。
