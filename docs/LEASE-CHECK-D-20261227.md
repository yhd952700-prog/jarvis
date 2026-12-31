# LEASE-CHECK-D 2026-12-27

租约残留 exact/secret/无界形状核查。lease 首批/b/c 与 redis-check
已判定面未重做；探针只临时目录先实证全中。判定仍归唯一权威
`src/common/lease_value.py`（secret 形委托
`session_value.secret_shaped_text` 有界窗口，无第二份扫描）。

## 真缺陷与修复

1. **secret/bidi id 骑行**：secret 形、bidi（Cf）computer/space/bot/
   capability/decision/optional 文本照收进租约行与 TS 快照；evil-eq
   对象 `== ""` 读空 optional。现 id/decision/optional 拒
   Cc/Cf/Cs/Zl/Zp 与 secret 形，空只认 exact 空串。
2. **evil 数值造 fence**：int 子类 `__le__/__ge__` 把 10^30 读进
   fence/expiry_ms；float 子类 `__float__` 把心跳间隔造 999999。
   现 fence/expiry/era/epoch_ms/heartbeat 全 exact 类型。
3. **垃圾 heartbeat default 回吐**：NaN/负/evil default 原样返回，
   重造忙转心跳。现 default 本身判定，垃圾读 300、封顶 600。
4. **evil 容器造 admin**：list 子类 `__iter__` 从空列表造
   `["admin"]` capabilities/id_list/endpoints。现全 exact 容器。
5. **mapping 浅拷贝别名/钩子/无界**：`dict(item)` 别名嵌套输入
   （事后改输入即改已判定租约，可塞 secret）、evil dict 造行、
   巨串/NaN/深嵌套照进 IPC。现 `mapping_or_none` exact dict
   有界 plain 快照（深≤6、节点预算、键/值 secret/bidi 拒绝）；
   dual_engine lease_check own / lease_renew / lease_release
   改走同一快照，不再 `isinstance(Mapping)` + `dict()` 二次读。
6. **redis 界垃圾**：`low`/​`max_len` evil int 绕界。现界 exact
   有界判定；holder 复用 id 判定（删第二份 secret/bidi 扫描）。

配套：lease-check-b 夹具过期年 2999 超 expiry 上限基线同红，
改 2027（断言不变）。

## 验证

守卫 `tests/test_lease_check_d_guards.py` 先红 5 后绿 6；
窄回归守卫+lease 首批/b/c+dual computer contract 29 passed
（`--noconftest` 高载标注，终态以 CI 为准；redis 守卫本地缺
cachetools 未跑）。ruff F,E9 净；tests 零删除。

残留：存量坏行读面清洗不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。如实未验：CI 终态、全量 conftest、
常驻旧树、Windows 真机、真 Redis/etcd/TS sidecar 部署。
