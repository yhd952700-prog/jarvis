# Origin 核查续批 b（origin-check-b，2026-12-27）

origin 残留面；首批/cors/host/returnurl 已判定面未重做。
探针先实证（只临时目录），守卫
`tests/test_origin_check_b_20261227.py` 先红 4 后绿。
判定仍归唯一权威 `src/common/origin_value.py`。

## 真缺陷与修复

1. **relay 手写第二份 Origin 判定**：`origin_is_own`
   字符串等值比 authority——无效端口（99999）/双冒号/
   双点/secret 形/巨长主机只要 Origin 与 Host 同串就读
   自家；默认端口省略、尾点、IPv6 规范形的真自家来源
   反被误拒。现委托 origin_value
   `http_same_origin_as_host`（Origin 序列化形/Referer
   带路径两口径，https 不读自家的中继契约保留），
   `_one_header` 先量长（8192）后 strip。
2. **升级旗假值放行**：`urls_same_origin(
   allow_upgrade="false")` 真值读升级同源，凭据保留面
   假值开口。现只认 exact True。
3. **secret 形主机骑行**：secret 形主机照进 canonical
   Origin（allowed_origins/日志）。现 parse_origin 拒绝
   secret 形主机（委托 redaction.contains_secret）；
   Origin/Host 巨长填充先量长后 strip，不整段拷贝。
4. **回环放行手写等值**：gateway.main
   `loopback_origin_allowed` 端口等值判定 bool（True 对
   1 端口）/float/evil int 照放行；同源回环 docker 路
   client_host/raw_host evil strip 钩子造私有 IP/回环
   Host，容器 raw_host 崩面。两判定收归 origin_value
   （`loopback_origin_allowed` exact int 端口、
   `same_origin_loopback_allowed` exact
   forwarded/docker 开关），main 只读 env 后委托。

残留：存量坏行读面清洗不回写不删（Hughes 已批删，须
备份+清单+CI 绿轮，本线未删数据）。如实未验：CI 终态、
全量 conftest、常驻旧树、真浏览器/真手机中继、
Windows 真机。
