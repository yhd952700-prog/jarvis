# 代理核查续批 b 登记（proxy-check-b，2026-12-27）

范围：proxy-check 20261226 / cert-check https_proxy 已判定面不重做，
找代理残留面。判定仍归唯一权威 `src/common/proxy_value.py`
（新增 `judged_no_proxy_env`），探针只临时目录先实证全中，守卫
`tests/test_proxy_check_b_20261227.py` 先红 5 后绿 5。

## 真缺陷与修复

1. **evil 子类钩子照跑**：str 子类 `strip()` 把
   `javascript:evil` 读成合法代理、list 子类 `__iter__` 无界造
   可信网、XFF `split()` 造跳。现全 exact 类型，钩子不跑；
   trusted/judged_proxies exact 容器切片封顶 1000、去重。
2. **代理主机形状 httpx 崩/分歧**：代理字符/bidi 主机判定照过、
   httpx IDNA 构造崩；反斜杠、% 编码主机、空 userinfo、空标签、
   IPv6 zone、超长端口文本照收。现全拒绝，合法下划线/尾点/
   凭据/IPv6 照过。
3. **无界物化**：NO_PROXY 超长串全量 split、trusted 列表
   `list()` 全量物化、judged_proxies 无界迭代。现文本 64KiB
   封顶、容器切片封顶。
4. **ip_in_networks 假真/崩**：evil 网 `__contains__` 恒真读
   可信、evil addr 对象崩。现只认 exact IP/网对象。
5. **peer unicode 桶**：全角/中文 token 照作限流桶身份。现
   ASCII token 才保留，其余 unknown。
6. **NO_PROXY 清理删绕过意图**：方括号条目被删（绕过丢失）、
   `host:banana` 照崩 httpx 构造。现 `judged_no_proxy_env`
   改写 `[::1]`→`::1`、`host:banana`→`host` 保留绕过，
   垃圾/超限删除；env_parse 委托。
7. **OpenAI 篡改 proxy 原样挂载**：`self.proxy` 篡改垃圾后
   `_get_client` 原样传 httpx、`_env_proxy_applies` 垃圾真值
   关环境代理。现使用时判定（Anthropic 同口径）。
8. **诊断假已配置**：垃圾代理值/ALL_PROXY（客户端不读）读
   proxy_configured。现只认判定过的 HTTP(S) 代理。
9. **jcode 垃圾代理透传**：`javascript:evil` 等原样进子进程
   env。现代理变量判定、NO_PROXY 改写、垃圾丢弃，SSL 变量
   维持原判定。
10. **网关 trusted 裸串逐字拆**：runtime 裸串 `tuple()` 逐字
    成网段条目、配置列表无界迭代。现 judged_proxies exact
    有界（裸串一条）。

验证：守卫 5 passed；窄回归守卫+proxy 首批+cert+throttle
两批+xff 31 passed / 3 红为 stash 基线同红（proxy 首批
Anthropic 源串断言、throttle 两例）；jcode+diagnostics+
proxy-bypass+net-guard+httpx 86 passed / 9 红为稀疏树缺
error_types 基线同红（`--noconftest` 高载标注，终态以 CI
为准）；ruff F,E9 见 journal。

残留：存量坏配置不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）；非 SDK provider 显式 proxy 不挂载
口径不变；ALL_PROXY 客户端不读口径不变（jcode 上游自用
保留判定透传）。未验：CI 终态、全量 conftest、常驻旧树、
Windows 真机、真代理/真账号。
