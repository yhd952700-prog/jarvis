# TTL-CHECK-E 20261228

TTL 残留新形状；ttl a/b/c/d、expiry a-g、clock/timestamp/
retention/purge/lease/grant/deadline 已判定面未重做。判定归
唯一权威 `src/common/ttl_value.py`（clamp/default 语义仍委托
duration TS 核心），缓存归 `src/common/ttl_cache.py`，不另立
副本。24 家嘲讽常开到他们嘲我们变态真狠；本批还账：直走
duration 的 TTL 面影子拼写照收、`|=` 绕过打戳、篡改 _ttl
永生。

真缺陷与修复：
1. 直走 duration 的 TTL 面影子/evil 照收：confirm max/issue、
   avatar completed/event、host approval、context store、
   rate idle、inbox dedupe 存量 ttl 此前直调
   bounded/clamped/duration_or_default，float() 探针收全角/
   阿拉伯数字、`1_000`/`+30`/`1e3`/填充与 evil float/str
   子类钩子（ttl-check-d 已在 TTL 权威拒绝）。现 ttl_value
   新增 `clamped_ttl`/`ttl_or_default`（exact 类型+规范十进制
   形状门，clamp/default 语义委托 duration，窗口/默认判定同
   env_ttl），六面全部委托；规范文本 `30`/`30.5` 保留，
   有限越界钳制、垃圾读默认/短窗不变。host approval 低界
   1 秒判定保留。
2. auth TTL env 影子拼写：`JARVIS_AUTH_TTL_SECONDS` 全角/
   `1_000`/`1e3` 经 int(float()) 照收。现走 env_ttl_seconds
   （影子读默认 900、有限钳 [60, 7d]、规范文本保留），
   refresh 同口径。部署注意：非法 env 不再 warning，读默认。
3. BoundedTtlDict `|=` 绕过：dict.__ior__ 不打戳（条目生而
   已死、dict() 崩 KeyError）、过期泄漏、键/max 判定跳过。
   现 `__ior__` 走 update 判定打戳（dict/BoundedTtlDict/
   有界 pairs），`__or__` 先 prune。
4. BoundedTtlDict 篡改内部：`_ttl=inf` 条目永生、`_ttl=str`/
   `_stamps` 垃圾崩读、`_max_entries` 篡改无界、无戳 raw
   条目（dict.__setitem__ 绕写）泄漏。现每面重判定
   _ttl/_max_entries/_stamps（垃圾读默认顶/默认 TTL），
   prune 清无戳/坏键 raw 条目。

存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）。
部署注意：影子/evil TTL 今后拒绝或读默认/短窗；auth TTL
env 影子拼写读默认。未验：CI 终态、全量 conftest、常驻
旧树、Windows 真机、真账号。
