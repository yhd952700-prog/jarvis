# httpx 核查登记（httpx-check，2026-12-26）

新唯一判定权威 `src/common/http_value.py`（头名/头值委托
`http_headers`）；redirect-check-b 重定向判定、origin/host/
cors 面未重做。探针先实证，守卫
`tests/test_httpx_check_20261226.py` 先红 6 后绿。

## 真缺陷与修复

1. **超时无限挂/垃圾照收**：单出口 timeout=None 读无限等、
   NaN/inf/负数/0/bool/字符串/1e18 照收，httpx.Timeout 任一
   面 None 同。现有限正数封顶 3600s，垃圾拒绝零请求。
2. **method/URL 形状**：空 method 照发、list method 裸崩、
   ftp URL 照发、userinfo 凭据随异常 request.url 原样泄漏、
   坏端口/空格主机迟崩。现 method token 归一、URL 只认
   http(s) 有 host 无 userinfo（凭据走 headers/auth）。
3. **头注入/合并**：CRLF 值、坏头名照进请求，重复
   Authorization 被 httpx 合并成 `a, b`。现委托 http_headers
   判定，同名异值拒绝、同值折叠。
4. **params/body 形状**：裸串 query、params None/NaN/inf 照发
   （`a=nan`），content/data 垃圾迟崩，json NaN 迟抛。现
   出口预判拒绝。
5. **transport/auth 迟崩**：垃圾 transport 构造照收、关闭时
   AttributeError。现构造判定；单出口扩 base_url/headers/
   auth 判定面（供收敛直用面，不造第二出口）。
6. **直用面绕单出口**：channels（Telegram/Twilio）、x、
   kernels/network、google_sheets、meta_social、media、
   be_suggest webhook、gateway/models 探针、mcp 探针此前
   直用 httpx.Client/get/post，绕凭据安全重定向与形状判定。
   现全收敛单出口，follow_redirects/trust_env 原口径保留；
   kernel timeout 配置垃圾回默认 5s（此前 float() 崩构造）。
   测配套：channels Fake 接受单出口 kwargs、kernel 代理
   fixture 改子类包装（单出口子类化要求真类）。

登记残留：providers SDK 面（httpx.Client 交 openai/anthropic
SDK 类型校验、verify/proxy 显式）与 model_hub/oauth（显式
proxy/CA、follow_redirects=False）维持直用，单出口暂无
proxy/verify 面；存量坏配置不回写（删数据待 Hughes 批）；
userinfo URL 改走 headers/auth 为行为收紧。
