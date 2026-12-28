# TRANSPORT-CHECK 2026-12-27

传输残留核查。判定仍归唯一权威 `src/common/http_value.py`
（出站传输/auth 形状）与 `src/sync/transport.py` 本体
（严格 JSON 委托 `atomic_value.strict_json_loads`、信封判定
委托 `sync_value.envelope_parts`）。httpx-check、http-check、
header/bearer/host/origin/cors、sync envelope 已判定面未重做；
探针只临时目录先实证。

## 真缺陷与修复

1. **鸭子/描述符/元类/static 传输判定照收迟崩**：
   `http_transport_or_raise` 只看类上 `handle_request`/`close`
   可调用——鸭子对象、描述符、元类 property、staticmethod
   全过判定，请求时才 `__enter__` AttributeError 迟崩；描述符
   钩子还在判定里跑并回吐 secret。现只认 MRO 有 httpx/httpx2
   `BaseTransport`、四方法在类字典为普通函数、实例字典无影子
   的真同步传输，全程不 getattr；异步传输同拒。
2. **实例影子判定照收**：真传输实例影子 `handle_request`
   垃圾/影子 `close` 此前只判类照收，请求 not-callable /
   关闭 secret 异常。现影子一律拒绝。
3. **auth_flow 描述符钩子**：同类钩子在 auth 判定里跑。
   现只认真 httpx `Auth` 子类 + 类字典普通函数 + 无影子；
   BasicAuth 照常。
4. **同步证明 exact/有界**：evil str `strip()` 造当前时间戳、
   evil list 迭代造哈希、存量哈希表无界逐个 HMAC（2 万条
   数秒）此前照收。现 ts exact 有界十进制/int、nonce/pub/proof
   exact、哈希表 exact list/tuple 封顶 1024、存量行只认
   64 hex。
5. **封/开严格 JSON**：evil dict、NaN/inf 此前照封出对端必拒
   信封；重复键 last-wins、NaN、1e999、500 深嵌套明文此前
   照收。现封 exact dict + `allow_nan=False` + 密文上限，
   开走 `strict_json_loads` + 深度封顶 100；`_unb64` exact
   有界（pub 4096、ct 既有上限）；`seal_request` 只认真
   `ClientSession`。

## 验证

守卫 `tests/test_transport_check_20261227.py` 先红 4 后绿 4；
窄回归守卫 + http-check + httpx-check + sync-check-d +
global28/29 共 32 passed（`--noconftest` 高载标注，终态以
CI 为准）；ruff F,E9 净；tests 零删除。

残留：存量坏行读面清洗不回写不删（Hughes 已批删，须备份+
清单+CI 绿轮，本线未删数据）；传输 handle 返回垃圾响应为
httpx 本体契约面，未在此另造判定。未验：CI 终态、全量
conftest、常驻旧树、Windows 真机、真上游/真双机同步。
