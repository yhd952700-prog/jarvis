# PROXY-CHECK-F 2026-12-28

代理残留新形状；proxy 首批/b/c/d、cert、xff 已判定面未重做
（e 停线无代码，本批接管）。判定仍归唯一权威
`src/common/proxy_value.py`（命名实体委托 grant、填充字形委托
path，不另立副本）。24 家嘲讽按 Hughes 令常开到变态真狠。

## 真缺陷与修复（探针只临时目录先实证全中）

1. **垃圾/重复前缀藏真条目**：NO_PROXY bypass/judged、trusted
   networks、ip_in_networks 只扫/切前 1000 原始行，1000 条垃圾
   或重复行后的真条目永不入集。现有界扫 10000、收集至帽
   1000、重复不吃帽。
2. **Unicode 句点第二身份/回环骑代理**：`localhost。`、
   `127。0。0。1`、`alice。example。com` 照作代理主机；
   env 对 `localhost。` 照挂代理。现代理主机拒绝句点拼写，
   bypass 归一折叠句点，env 句点/填充字形主机读直连。
3. **实体/注入主机照骑**：`alice&ampbob`/`alice;bob`/
   `alice|bob` 照作代理主机与 NO_PROXY 条目（judged 照保留、
   永不匹配），实体用户名照骑。现主机注入标点拒绝、judged
   丢弃、用户名命名实体拒绝；下划线主机保留。
4. **judged 影子重复**：`alice/ALICE/alice.` 三条并存。现
   大小写折叠去重首拼写胜（d 批夹具预期配套，断言不降）。

## 验证

守卫 `tests/test_proxy_check_f_20261228.py` 先红 5 后绿 5；
窄回归 proxy 首批/b/c/d/f 24 passed + 1 红（d 夹具影子重复
预期，配套后 d+f 10 passed；`--noconftest` 高载标注，终态以
CI 为准）；ruff F,E9 净；tests 零删除。

残留：存量坏配置不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。部署注意：句点/实体/注入代理主机
今后拒绝，NO_PROXY 影子重复今后折叠一条。如实未验：CI
终态、全量 conftest、常驻旧树、Windows 真机、真代理/真账号。
