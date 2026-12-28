# NETWORK-CHECK-D 20261227

范围：网络残留影子/隐形/一致性形状——`network_value` 本体
（身份/handlers/routes/errors/history path/payload/投影）与
Message.from_dict 时间戳。network 首批（总线）、b（remote
verdict）、c（exact/secret/无界）、egress a-c、lan/proxy/httpx
已判定面未重做。探针只临时目录、假 secret 先实证全中。
判定唯一权威 `src/common/network_value.py`；身份委托
`catalog_value.label_or_none`，路径段别名委托
`path_value.alias_component_or_none`，payload 清洗委托
`export_value.clean_export_value`，无第二判定。

真缺陷与修复：

1. **影子身份分裂**：NFD/NFC 与 NBSP/表意空格拼写是两个
   destination/handler/route 身份，CGJ/变体选择符/tag/
   非字符/纯组合标记/纯 ZWJ 照进身份，空格/NBSP 拆分
   secret 绕 exact 脱敏照收。现身份委托 catalog label
   唯一权威 NFC/Zs 折叠、隐形拒绝、须可见实质，拆分
   secret compact 同判；ZWNJ/ZWJ 合法人名与 `svc.*`
   通配保留。NBSP destination 实测投递到空格 handler。
2. **handlers/routes 影子重复**：规范化重复 destination
   双注册、重复 route id 双匹配。现 handlers 规范键
   首注册胜，routes 规范 id 去重首行（排序后最高
   优先）胜。
3. **垃圾 limit cap 扩宽**：`cap=10**30` 使 limit 无界。
   现 cap 钳 MAX_HISTORY，负/垃圾 cap 读 0。
4. **errors/history path 影子 secret**：secret/拆分
   secret/CGJ 错误文本照进 stats；`CON.json`/尾 NBSP/
   CGJ 历史路径照写影子文件。现 errors 拒 secret/拆分/
   隐形（正文 emoji 变体选择符保留），history path
   逐段委托 path 别名判定，段内普通空格合法名保留。
5. **payload 总量无界/拆分 secret 骑行**：5×900k 字符串
   过节点预算，拆分 secret 与 CGJ 键、规范化重复键
   照进投影。现总文本封 MAX_PAYLOAD，清洗后拆分
   secret/隐形文本剥离、规范键首行胜。
6. **假时间戳/重试造形**：2099 年 created、delivered
   早于 created、retry 99>max 3 照呈现，from_dict
   未来 created 照收。现 created/sent/delivered 未来
   （>now+300s）读空/from_dict 拒绝（expires 可未来），
   先后不一致读空，retry 钳 max_retries。

验证：守卫 `tests/test_network_check_d_20261227.py` 先红 5
后绿 5；窄回归见 journal（`--noconftest` 高载标注，终态
以 CI 为准）；ruff F,E9 见 journal；tests 零删除。

残留：存量坏行读面清洗/跳过不回写不删（Hughes 已批删，
须备份+清单+CI 绿轮，本线未删数据）。如实未验：CI 终态、
全量 conftest、常驻旧树、Windows 真机、真外部传输/账号。
