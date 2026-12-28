# PROVIDER-CHECK-H 20261227
供应商残留面续批 h；a-g 已判定面未重做。判定归唯一权威
`src/common/provider_value.py`（数字主机委托 discovery_value）。
探针只临时目录先实证全中，守卫先红 6 后绿 6。

真缺陷与修复：
1. 影子身份：NFD/NFC、NBSP 拼写是两个 provider/model/health 身份，
   CGJ/变体选择符/非字符/纯组合标记/纯 ZWJ 照收。现 _single_line
   NFC+Zs 折叠、隐形身份拒绝、须可见实质，ZWNJ/ZWJ 合法名保留；
   空格拆开的 secret compact 后仍拒绝。
2. 垃圾 default 骑行：secret/容器 name/model/text default、retries
   default 999/"y"、max_tokens default 10**30 原样返回。现 default
   同判定/钳制，垃圾回落常量。
3. base_url 主机形状：example..com、-bad-.com、999.999.999.999、
   %-编码主机照过。现标签形状+discovery numeric_host_ok，
   localhost/IP/单标签 LAN/尾点保留。
4. timestamp 假形状：banana/9999 年/裸日期照存照读。现须真实过去
   ISO 时间戳（300s 容差、年份>=2000）。
5. kwargs/capabilities：1e308 float 照收、规范化重复键影子覆写、
   NBSP 插入 secret 绕脱敏。现 float 封 1e12、首行胜、compact 判定。
6. labels derived 垃圾骑行、credential_ref 穿越段（../、a/../b、
   /abs）照收、api_key CGJ 照收。现 derived 同判定、穿越拒绝
   （connctr/github 保留）、api_key 隐形身份拒绝。

残留：存量坏行读面清洗不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮）。未验：CI 终态、全量 conftest、常驻旧树、Windows
真机、真供应商账号。
