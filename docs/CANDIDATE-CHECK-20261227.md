# CANDIDATE-CHECK 20261227 候选核查
范围：候选残留面——candidate_value 价格/来源/池扫描判定、auto_pick
候选发现/默认参照/设置写面；pick-check（设置强转/身份白名单/负价/
池封顶去重/发现 evil profile）、model-check a/b/c 已判定面未重做，
探针只临时目录、假值先实证全中。判定扩唯一权威
src/common/candidate_value.py。
真缺陷与修复：
1. 巨型整数价 10**400 float() OverflowError 崩 pick；天文价
   1e30 照进价格事实扭曲最便宜/参照/节省。现 MAX_PRICE 1e6
   （每千 token 美元，远超真实价），超界读未知价永不报 0。
2. price_source evil str __eq__ 崩判定、恒真 __eq__ 骑任意来源
   串进候选池。现 exact 文本 + 词表，垃圾读 unknown。
3. 池扫描只看前 1024 项，垃圾在前时有效候选被丢、假报无可用
   模型。现扫描封顶 65536、输出仍封顶 256 去重。
4. 候选发现注册表价异常整面崩且 secret 外抛；重复 model_id
   照入；垃圾 profile 占满前 256 时有效模型被丢、退回静态目录
   假候选。现逐行隔离（价失败读未知）、去重、扫描全部输出封顶。
5. 默认参照只看前 256 条记录，真默认在后被忽略、回落最贵代理
   冒充参照。现扫描全部记录。
6. 设置写到既有目录 IsADirectoryError 带临时路径回吐。现中性
   ValueError 零写入。
验证：守卫先红 6 后绿 6 passed；窄回归守卫+candidate 旧守卫+
pick+dual model-pick 20 passed，model-c+savings+v10 组合
34 passed/9 红（--noconftest 高载标注，终态 CI；v10 单例
test_models_auto_pick_endpoints 单跑绿，组合红为既有顺序/高载）；
ruff F,E9 净。
残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮，
本线未删数据）。
未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真
provider/账号。
