# NETWORK-CHECK-C 20261227

范围：网络残留面 exact/secret/无界形状——`network_value` 判定、
Message 投影/from_dict、适配 serialize/deserialize、历史文件
load/append/rewrite、route scope/pattern/lifecycle。network 首批
（总线路由/适配/history）、b（remote verdict）、egress/lan/proxy/
httpx 已判定面未重做。探针只临时目录、假 secret 先实证全中。
判定唯一权威 `src/common/network_value.py`；payload 清洗委托
`export_value.clean_export_value`，严格 JSON 委托
`atomic_value.strict_json_loads`，历史重写委托 `atomic_write`。

真缺陷与修复：

1. **evil 子类/eq 绕判定**：evil-eq scope `banana` 过
   `clean_routes`、消息 scope 过门后 `_scope_rank` 裸崩；evil
   list/dict 钩子进 clean_*。现全 exact 类型，scope 只认
   exact L0-L7，扫描封顶（routes/history 10000、adapters/
   handlers 1000、errors 只留末 100）。
2. **property 钩子崩/回吐**：篡改 Route/Message/Adapter 子类
   property 在 clean_*/to_dict/stats/history 崩并回吐 secret。
   现字段全读实例字典，adapter send 只认实例字典 callable
   或类函数，property 永不跑。
3. **投影 secret/NaN 骑行**：`to_dict`/serialize 原样带
   `api_key`/Authorization/secret 形值与 NaN，篡改子类
   `to_dict` 覆盖照发，共享引用 DAG 膨胀、巨 int 裸崩。
   现 judged projection：敏感键/secret 形值剥离、非有限读
   None、节点/深度预算先行，超预算 serialize 拒绝。
4. **deserialize 不严格**：重复键 last-wins 换 destination、
   NaN/Infinity 照收、evil bytes 长度谎报绕 1MiB 上限、
   深嵌套/代理字符照收；from_dict evil dict get 钩子崩、
   9999 年时间戳照收、headers/metadata/content secret 照存。
   现 exact bytes + strict JSON + exact dict，payload 入口
   清洗，时间戳有界 ISO（1970-2100）。
5. **secret 形身份照收**：secret 作 source/destination/
   correlation 照进历史/统计/投影。现构造判定拒绝，
   route/pattern/adapter 名同判。
6. **历史文件符号链接跟随**：load/append 跟随 symlink 读写
   目标、rewrite 的 `.tmp` symlink 覆写目标、5 万坏行错误
   列表无界、重复键/NaN 历史行照载。现 load/append 拒
   symlink/非普通文件（O_NOFOLLOW），rewrite 走 atomic_write
   整体替换不跟随，错误封顶 100，历史行 strict 解析。
7. **route 篡改崩**：evil pattern `endswith` 钩子崩、
   lifecycle 篡改字符串崩 `.value`。现 pattern/destination
   exact 文本，lifecycle 标签判定，route/message 字段全读
   实例字典，adapter send 走判定 callable。

验证：守卫 `tests/test_network_check_c_20261227.py` 先红 6
后绿 6；窄回归守卫+httpx 12 passed（`--noconftest` 高载
标注，终态以 CI 为准）；正常内部投递+历史往返实测完好；
ruff F,E9 净。

残留：存量坏行读面清洗/跳过不回写不删（Hughes 已批删，
须备份+清单+CI 绿轮，本线未删数据）；消息 content 本体
内部投递不清洗，只投影/入口清洗。如实未验：CI 终态、
全量 conftest、常驻旧树、Windows 真机、真外部传输/账号。
