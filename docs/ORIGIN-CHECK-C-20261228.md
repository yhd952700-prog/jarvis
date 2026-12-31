# ORIGIN-CHECK-C 2026-12-28

来源核查续批 c：origin 残留新形状。origin 首批/b、cors a–c、
csrf、websocket、referer 已判定面未重做，探针只临时目录先
实证全中。判定仍归唯一权威 `src/common/origin_value.py`
（主机拒绝判定收敛 `_host_refused` 一处，拆分 secret 委托
auth 权威），不另立副本。24 家嘲讽按 Hughes 令常开到变态
真狠，本批还账点：影子空白 Origin 照放行、拆分 secret
主机骑名单、urls 同源判定与 Origin 面分裂。

## 真缺陷与修复

1. **影子空白填充 Origin 照放行**：`parse_origin_or_none` /
   `same_origin_as_host` 用 Python `strip()`，NBSP/U+3000/
   VT/FF/EM 空格/CR/LF 填充的回环 Origin 被 CSRF/WS 闸读
   白名单放行；Referer/Sec-Fetch/relay 面早已只剥 OWS
   （空格/Tab）。现 Origin/Host 面只剥 OWS，docker 网关
   对端地址不剥空白（填充形读垃圾 fail-closed）。
   auth/a2a 消费面先 `strip()` 再判定同病（影子空 Origin
   读缺席），现只剥 OWS、影子空在场判定拒绝。
2. **拆分 secret 形主机进 canonical Origin**：`s_k-…`
   主机 `contains_secret` 不命中，照进 allowed_origins/
   日志；Referer 面早已委托拆分 secret 权威。现主机判定
   委托同一权威，Origin/Host 两面同拒。
3. **urls_same_origin 判定分裂**：未指定地址
   （0.0.0.0/[::]）、userinfo、secret/拆分 secret 主机
   两 URL 读同源，凭据保留面（重定向/adapter）与
   parse_origin 拒绝口径不一致。现任一侧命中即不读同源。

## 验证

守卫 `tests/test_origin_check_c_20261228.py` 先红 3 后绿
3；窄回归 origin 首批/b/c + cors a–c + csrf + websocket
+ referer + relay-d + guard **42 passed / 4 failed**
（`--noconftest` 高载标注，终态以 CI 为准；4 红为基线
既有：cors 旗标三批 `parse_bool_or_none(True)` 读 None、
relay-d 设备身份，皆他线 bool/principal 面，非本批改动
文件）；ruff F,E9 净；premerge 脚本不在稀疏树未跑如实；
tests 零删除。

## 残留与部署注意

存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮，
本线未删数据）。部署注意：影子空白填充的 Origin/Host
今后拒绝（浏览器序列化形与 OWS 填充不变），拆分 secret
形主机今后不入名单，userinfo/未指定/secret 主机 URL
今后不读同源（凭据不保留）。如实未验：CI 终态、全量
conftest、常驻旧树、Windows 真机、真浏览器/真账号。
