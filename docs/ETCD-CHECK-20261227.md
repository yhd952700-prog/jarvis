# ETCD-CHECK 2026-12-27

范围：etcd 残留 exact/secret/无界形状。lease 首批/b/c/d、
redis-check、version-check-c（etcd version/CAS succeeded）、
grant-check-b（etcd grant TTL/ID）已判定面未重做；探针只
临时目录先实证全中。判定归唯一权威 `src/common/lease_value.py`
（行/计数/caps/holder 委托 redis-check 已判定形状，无第二份；
base URL 委托 catalog_value、严格 base64 委托 codec 权威）。

## 真缺陷与修复

1. **垃圾存量行崩/骑行**：token/era 垃圾崩 validate/current
   的 `int()`、caps 垃圾崩 `json.loads`、裸串 caps 逐字拆、
   dict caps 取键、secret/bidi holder/caps 照进 LeaseView、
   非 UTF-8 行裸崩、巨 caps 深嵌套 RecursionError。现行全
   判定（`etcd_row_or_none`），毒行读 free、validate/renew/
   release 拒绝，同 owner 续租回写判定 caps。
2. **计数器垃圾**：epoch/token 计数垃圾崩、负数造负令牌/
   负纪元、天文值照封。现 exact 有界计数，垃圾 fail-closed
   抛 `CoordinationUnavailableError`，current 毒 epoch 读
   free（redis 同口径），计数耗尽拒绝。
3. **垃圾应答读成功**：ping/CAS/grant/version 回 `"false"`
   等垃圾照读已连接/已获取/已消费（重放 fail-open）。现
   ping/CAS 只认真 bool、grant/version 判定，垃圾 fail-closed。
4. **适配器信封裸崩/回吐**：kvs/item/value 垃圾形状崩
   get/get_prefix（AttributeError/binaries 裸错）、前缀外行
   照计数、无界扫描；`file:`/userinfo base URL 与 NaN 超时
   照进 httpx；容器/evil 子类键 repr 骑行；500 应答文本与
   异常原文回吐（secret 骑行）。现信封判定+封顶+前缀复核、
   URL/超时判定、键值 exact 有界、错误只报类型/状态。
5. **endpoint/connect**：垃圾端口崩 connect 裸 ValueError、
   scheme/userinfo 残段骑进网关 URL、不可达错误回吐
   endpoints。现 endpoint 判定（host[:port]/[ipv6][:port]），
   错误中性不回吐；count_live prefix 判定、扫描封顶、
   evil 键不崩不计数。

## 验证

守卫 `tests/test_etcd_check_20261227.py` 先红 5 后绿 5；
窄回归守卫+coordination etcd 子集 32 passed/2 skipped、
lease 首批/b/c/d+version-c+grant-b 35 passed（redis 守卫
本地缺 cachetools 未跑，既有环境）；`--noconftest` 高载
标注，终态以 CI 为准；ruff F,E9 净；tests 零删除。

残留：存量坏行读面清洗不回写不删（Hughes 已批删，须
备份+清单+CI 绿轮，本线未删数据）。如实未验：CI 终态、
全量 conftest、常驻旧树、Windows 真机、真 etcd 服务。
