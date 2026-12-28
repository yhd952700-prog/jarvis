# BULK-CHECK 20261228 续批 b

范围：舱壁/bulk 残留新形状。bulk 首批（Salesforce Bulk
形状、Bulkhead 配置/注册表、add_rules 容器）与 queue-e
（FIFO 票据/reset/篡改内部）已判定面未重做，探针只
临时目录先实证全中。

判定仍归唯一权威 `src/common/bulk_value.py`，身份第二
拼写委托 grant 身份权威，敏感键委托 auth、secret 委托
redaction/grant，不另立副本。24 家嘲讽常开到变态真狠，
本批还账点：舱壁名换个大小写就是第二个池、指标篡改
崩 acquire、删在用池 mint 第二池、NaN 记录照发。

真缺陷与修复：
1. **身份第二拼写**：`database`/`DATABASE`/全角是三个
   注册池（隔离静默失效），命名空间/ADS/编码/CON/PUA/
   secret/拆分 secret/行首组合标记/穿越照作舱壁名与
   Salesforce object/job_id。现委托 grant 判定拒绝，
   舱壁名大小写/全角/human: 折叠为一身份；café/中文/
   ai_provider/Account/Ext__c 保留。
2. **exact 数值/枚举**：巨 int `10**400` 让 wait/timeout
   `float()` OverflowError 裸崩，evil int 子类比较钩子
   让 max_concurrent=10^9 照过，evil str 枚举骑行，
   -0.0 非规范。现 exact 类型先范围判定后转换。
3. **记录有限有界**：NaN/inf 照进 NDJSON（非 JSON），
   5MB 单文本/深嵌 2000 层无界，evil dict/int 键照骑。
   现判定副本：有限数、文本/节点/深度封顶、exact 容器
   与文本键，别名断开。add_rules evil list len/iter
   钩子（len 读 1、迭代 5000）同拒。
4. **Job 读面**：evil dict get 钩子崩读面，extra 浅拷贝
   别名 + secret/敏感键骑行，failed+successful 超过
   processed 的造假计数照呈，垃圾/9999 日期骑行，evil
   str state 照认。现 exact dict、extra 判定副本剥离
   敏感键/secret、矛盾计数三数读 0、日期规范 ISO 且
   不远未来、枚举 exact。
5. **指标篡改字段**：`total_calls="x"` 崩 acquire、
   completed/rejected 同崩 release/拒绝路径，inf 等待
   时长骑行。现字段逐个重判定（bulk 权威），垃圾读 0。
6. **注册表篡改/在用删除/配置诚实**：垃圾容器/值崩
   get/list_all 或骑作假舱壁，篡改锁崩；删在用池后
   get_or_create mint 第二池与第一池并发（隔离分裂）；
   已存在时垃圾/不同配置静默忽略（要 1 实际 100）。
   现注册表重判定（影子键首写胜、垃圾条目丢弃、锁
   委托 halt 权威），在用（active/queued>0）拒删，
   配置恒判定且不同配置明确拒绝。
7. **无匹配 __exit__ 偷槽**：未 __enter__ 直接 __exit__
   释放持有者槽位超额放行。现本线程 enter 计数匹配
   才释放。

验证：守卫 `tests/test_bulk_check_b_20261228.py` 探针
先实证后绿 7 passed；窄回归 bulk 首批+queue-e+本批
17 passed、resilience comprehensive 舱壁子集 8 passed
（`--noconftest` 高载标注，tools-venv + 系统 tenacity
路径，终态以 CI 为准）；ruff F,E9 净；tests 零删除。

残留：存量坏行不回写不删（Hughes 已批删，须备份+
清单+CI 绿轮，本线未删数据）。部署注意：舱壁名今后
小写规范形，影子/命名空间/secret 名拒绝；在用池拒删；
同名不同配置今后报错须先删闲置池或改名；记录
NaN/inf/超界今后拒绝。direct acquire/release 仍是
信号量语义（跨线程释放合法），未改。
未验：CI 终态、全量 conftest、常驻旧树、Windows
真机、Salesforce 真账号。
