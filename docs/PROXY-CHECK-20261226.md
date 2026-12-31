# 代理核查登记（proxy-check，2026-12-26）

新唯一判定权威 `src/common/proxy_value.py`（代理 URL / NO_PROXY
绕过 / 环境代理选择 / 可信代理网段）；httpx-check 单出口形状、
redirect/origin/host/cors 面未重做。探针先实证，守卫
`tests/test_proxy_check_20261226.py` 先红 6 后绿。

## 真缺陷与修复

1. **代理 URL 无判定**：`proxy_or_none` 只查单行无空格，
   `javascript:evil`/`ftp://`/无主机/坏端口/带 path-query/
   裸 `host:port` 照收——httpx 迟崩或静默直连，SSRF 守卫却已
   按「走代理」跳过 DNS 层。现只认 http/https/socks5/socks5h
   有 host、端口合法、无 path/query/fragment；代理凭据
   userinfo 合法保留（调用方绝不记录）。
2. **request_uses_proxy 形状**：list URL 崩 AttributeError、
   explicit_proxy 垃圾真值读走代理、`trust_env="false"` 照读
   环境代理、环境代理垃圾照读走代理。现全判定 fail-closed
   （读不走代理、多做 DNS 校验）；NO_PROXY 补 CIDR 与
   scheme 形条目（宽绕过口径）。
3. **oauth 环境代理跨 scheme 回退**：只配 HTTP_PROXY 时 https
   凭证请求被挂上该代理（与 net_guard 同口径声明矛盾）；
   NO_PROXY 通配 `*.example.com` 不认；回环只认三字面量
   （127.0.0.2/mapped/0.0.0.0 照走代理）；垃圾代理原样挂载。
   现委托 `env_proxy_for_url`：exact scheme、NO_PROXY 并集、
   回环全形+未指定、垃圾读直连。runtime 同函数同修。
4. **OpenAI/Anthropic 显式代理**：OpenAI `self.proxy` 被原始
   kwargs/env 覆盖已判定值（list/`javascript:` 照骑行）；
   Anthropic 显式 proxy 存了却静默忽略直连；守卫传输层
   `_proxied` 只查非 None。现三处同走判定，Anthropic 真挂载。
5. **单出口无 proxy 面**（httpx-check 登记残留）：`httpx_client`/
   `http_request`/`http_stream` 扩 `proxy=` 判定面，垃圾拒绝
   零请求，transport+proxy 同传拒绝（不静默忽略显式代理）。
6. **可信代理/XFF 形状**：trusted_proxies 裸串逐字拆（配置面
   main 同病）、XFF 垃圾最右跳被跳过后采信更左伪造跳、
   mapped 对端/跳不认、`/0` 全信任照开、垃圾形状 str() 化。
   现裸串一个条目、链中任一垃圾跳整头作废、mapped 归一、
   `/0` 拒绝、跳数封顶 32。

登记残留：存量坏配置不回写（删数据待 Hughes 批）；非 SDK
provider（Ollama/DeepSeek 等单出口 trust_env=False）显式
proxy 仍不挂载、守卫 proxied=False 口径一致（配置面目前只
给 OpenAI/Anthropic/runtime 注入 proxy）；oauth 直用
httpx.Client 的 verify CA 面维持（proxy 已判定）；socks5 需
socksio 依赖、缺席时构造诚实报错不静默直连；jcode proxy
变量透传为子进程环境原样（上游自判）；ALL_PROXY 不计入口径
不变（urllib 不用、fail-closed）。
