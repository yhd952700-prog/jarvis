# CORS 核查续批 g（2026-12-28）

范围：CORS 残留新形状；cors 首批/b/c/d/e/f、origin
首批/b/c/e、csrf a/b、websocket、referer 已判定面未
重做。探针只临时目录先实证全中。判定仍归唯一权威
`src/common/cors_value.py`。24 家嘲讽常开到变态真狠，
本批还账点：max_age/端口崩面、星形编码通配漏检、
leet 影子键、垃圾判定行藏真条目。

## 真缺陷与修复

1. **max_age Decimal NaN 崩面**：`Decimal("NaN")`/
   `sNaN` 比较抛 InvalidOperation 崩配置加载。现
   非有限 Decimal 读默认。显式零形 `0e0`/`0x0`/
   `0o0`/`0b0`/`0.`/`.0`/`0_0` 与关词 `false`/
   `off`/`zero` 此前读默认 600 放宽预检缓存，现
   读 0；垃圾 `maybe` 仍读默认。
2. **巨型端口崩面**：5000 位端口数字让 prescreen
   `int()` 超转换上限崩配置加载。现端口拼写先限
   位数（前导零保留，`000443` 仍归一）。
3. **星形/编码通配漏检**：✢/✦/★/☆/⋆/⁑ 等星形
   字符与 `&ast`（无分号）/`&star;`/`&bigstar;`/
   `%u002a`/全角百分编码 `％2a`/`%２a`/过长
   UTF-8 `%c0%aa` 不算 wildcard_seen，生产启动
   拒绝被绕、静默丢弃。现星形字符集补齐、解码
   副本覆盖 NFKC/IIS/legacy 实体/过长 UTF-8。
4. **leet 影子键不认**：`enab1ed`/
   `allow_credentia1s`/`a11ow_origins`/
   `allow_0rigins`/`allow_or1gins`/`max_4ge`
   权威 entry/flag 判定不认（unknown 整节关只在
   main）。现 leet 折叠（1 双向）同判影子拼写，
   fail-closed。
5. **垃圾判定行藏真条目**：超长标签/标签连字符
   边缘/坏 punycode/坏 IPv6 的无效 origin 此前
   过预筛、吃光判定帽藏真 origin，且逐条先付
   昂贵 secret 判定。现廉价标签/主机/IPv6 形状
   先判，垃圾不吃判定帽；合法 punycode/IPv6/
   下划线主机保留。

## 验证

守卫 `tests/test_cors_check_g_20261228.py` 先红 5
后绿 5；窄回归见 journal（`--noconftest` 高载
标注，终态以 CI 为准）；ruff F,E9 见 journal；
premerge 脚本不在稀疏树未跑如实；tests 零删除。

残留：存量坏行读面清洗不回写不删（Hughes 已批删，
须备份+清单+CI 绿轮，本线未删数据）。部署注意：
上述星形/编码通配 origin 今后生产启动拒绝；leet
影子键今后 fail-closed；显式零新拼写今后读 0。
未验：CI 终态、全量 conftest、常驻旧树、真浏览
器、Windows 真机、真账号。
