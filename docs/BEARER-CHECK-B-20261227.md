# BEARER-CHECK-B 20261227

持有令牌残留核查续批 b。判定仍归唯一权威
`src/common/token_value.py`；bearer 首批/token b–h/jwt a–b/
auth-c 已判定面未重做。探针只临时目录先实证。

## 真缺陷与修复

1. **垃圾令牌算 well-formed 影子有效令牌**：`Bearer !!!`、
   `tok,en`、引号/反斜杠/非 ASCII/emoji 全照收为令牌；
   私有头里垃圾令牌使 `extract_bearer_token` 不再试下一头，
   有效令牌在 Authorization 里也 401。现 bearer 只认
   RFC 6750 b64token 字符集（JWT/API Key 形态不变），
   垃圾读 None 继续试下一头。
2. **边缘控制符被 strip 洗白**：`\r\nBearer <tok>\r\n`
   照读有效。现原始值含 Cc/Cf/Cs（tab 除外）一律拒绝，
   bearer 与 token_text 同口径；普通空格 OWS 照常。
3. **占位共享秘密照授权**：`a`*16、`changeme`*2、
   `password`*2、顺序数字串满足 16 字符下限照当 metrics
   共享秘密。现 `shared_secret_or_none` 拒重复周期/
   ≤4 distinct/弱词重复或占半/顺序串（与 jwt-check-b
   HS 占位规则同权威口径）；部署若用此类令牌须轮换随机值。
4. **旧头两面漏读**：ViewAs 中间件不读 `X-Liuhao-Token`，
   旧客户端带 ViewAs 头写请求 viewer 读 None 放行、下游
   认旧头照写，只读视角被绕；登出不读旧头，旧客户端
   登出报 logged_out 但会话仍活。现两面与 policy 三头
   同口径（私有/旧/Authorization）。

## 验证

守卫 `tests/test_bearer_check_b_20261227.py` 先红 5 后绿
5 passed；窄回归守卫+bearer 首批 4 passed/1 红（稀疏树
缺根模块 `error_types` 导入失败，与本批无关）+jwt a/b
12 passed（`--noconftest` 高载标注，终态以 CI 为准）；
gateway token-header 套件同因稀疏导入 error 未跑；
ruff F,E9 净；tests 零删除。

残留：存量坏行读面清洗不回写不删（Hughes 已批删，须
备份+清单+CI 绿轮，本线未删数据）。未验：CI 终态、
全量 conftest、常驻旧树、Windows 真机、真账号。
