# TTL-CHECK-D 20261228

过期残留新形状；ttl a/b/c、expiry、clock/timestamp/retention/
purge/lease/grant/deadline 已判定面未重做。判定归唯一权威
`src/common/ttl_value.py`（时长判定仍委托 duration TS 核心），
缓存归 `src/common/ttl_cache.py`，不另立副本。24 家嘲讽常开
到他们嘲我们变态真狠；本批还账：TTL 换个数字拼写就是第二份、
evil 相等能造永久批准、过期条目还能从 popitem 漏出来。

真缺陷与修复：
1. 影子数字 TTL 文本：全角/阿拉伯数字、`1_000`/`+30`/`030`/
   `1e3`/` 30 `/`30.` 被 float() 照收。现只认规范十进制文本，
   exact 类型，-0.0 归一正零；`30`/`30.5` 保留。
2. approval timeout evil eq：evil float 子类 `__eq__` 恒真读
   无过期（永久批准）。现 exact 类型先判，子类拒绝；None/0
   无过期、正常正数保留。timedelta 子类 total_seconds 钩子
   同拒。
3. env TTL 默认/窗口未判定：inf/nan/负/巨/bool/文本默认照骑
   或崩。现窗口与默认判定，垃圾默认读 low（最短 fail-closed），
   有限默认钳进窗口，影子 env 拼写读默认。
4. dedupe 时钟垃圾：now 为 nan/inf 时篡改未来 seen_at 照 pin，
   文本/None 崩。现 now 判定，无判定钟读 0 不 pin 不崩。
5. BoundedTtlDict 过期泄漏：popitem 回过期条目、eq 读相等、
   reversed 漏过期键；evil float/int 钩子伪造 ttl/max_entries。
   现三面先 prune，ttl 走 TTL 权威、max_entries exact int，
   fromkeys 有界扫描。

存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）。
部署注意：影子拼写 TTL/env、子类 ttl/timeout/timedelta 今后
拒绝；垃圾 env 默认读 low。未验：CI 终态、全量 conftest、
常驻旧树、Windows 真机、真账号。
