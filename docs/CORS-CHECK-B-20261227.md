# CORS 核查续批 b（2026-12-27）

范围：CORS 残留 exact/secret/无界形状；cors-check 首批
（20261226 归一/null/通配/methods/headers token/旗标垃圾/
生产回环）、origin 首批/b 已判定面未重做。探针只临时目录
先实证全中。判定仍归唯一权威 `src/common/cors_value.py`，
origin 解析委托 `origin_value.parse_origin_or_none`。

## 真缺陷与修复

1. **secret 形主机入名单**：`https://sk-….example` 照入
   allow_origins 并骑行 trusted_hosts/日志；origin_value
   已拒、cors 未拒，两面分裂。现 cors_origin 委托
   origin_value 判定，只做浏览器序列化形格式化。
2. **路径尾巴伪装**：`/./`、`/.`、`%2e/` 被 yarl 归一成
   `/` 后入名单，与 origin 序列化形口径分裂。委托后原始
   尾巴判定拒绝。
3. **evil 钩子造旗标**：evil dict `get`/`__contains__`、
   evil str `strip`/`casefold`、evil int `__float__` 把
   enabled/allow_credentials 造真。现 cors_flag 只认 exact
   dict，bool_value 探针只认 exact bool/str/int/float。
4. **巨长填充**：>512 原串先 strip 拷贝后量长照收。委托
   origin_value 长度先判。
5. **max_age 手写判定**：gateway.main 内 evil int 比较钩子
   绕 0..86400 界、evil str strip 造数字串。判定收归
   cors_value `cors_max_age_or_default`（exact 类型），
   main 只委托；env origins 切分封顶 1000，cors_cfg 只认
   exact dict。
6. **未指定地址来源**：0.0.0.0/[::] 入名单且非回环、生产
   回环过滤不滤，trusted_hosts 同骑行。origin_value 现拒
   unspecified IP 主机。

## 验证

守卫 `tests/test_cors_check_b_20261227.py` 先红 4 后绿；
窄回归见 journal（`--noconftest` 高载标注，终态以 CI
为准）；ruff F,E9；tests 零删除。

残留：存量坏行读面清洗不回写不删（Hughes 已批删，须备份+
清单+CI 绿轮，本线未删数据）。未验：CI 终态、全量
conftest、常驻旧树、真浏览器、Windows 真机。
