# Browser Use 审计登记（2026-12-29）

对象：browser-use/browser-use，约 12.4 万星，MIT（README 明示 MIT、GitHub 元数据 MIT；LICENSE 未逐字克隆核对，如实登记）。只静态审计公开资料，未安装运行、未操作真实站点/账号。

## 三堆
- 已有更强：审批门、Space 隔离、SSRF/egress 判定、CDP 绑定令牌门（Obscura 批）、浏览器形状唯一权威、密钥不进日志。
- 缺且值得学（已落地）：**域名限定密钥填充判定**——sensitive_data 可按域名 pattern 限定，密钥只在该域输入。此前贾维斯无此判定权威。落地 `src/common/browser_value.judged_secret_fill/secret_fill_may_type`：exact 只认同 host https，wildcard 只认子域不认 apex，http/userinfo 冒充/仿冒 host/垃圾一律拒绝。
- 不学（禁区）：stealth 隐身绕反爬、CAPTCHA 代解、住宅代理绕封、云端浏览器默认、模型写 Python 直连 CDP 无审批。

## 逐点嘲讽还账
- 人家密钥按域名限定，贾维斯填密钥不看域——已落地判定还账。
- 人家 12 万星三端能跑，贾维斯 CI 红、真后端没接、Windows 没验、正式包没有——仍欠，如实。
- 人家明说 domain restriction 不是沙箱，贾维斯别把判定当隔离——登记：判定只是门，真隔离靠 Space/审批。

## 登记触发
- allowed_domains 导航白名单判定（与 egress 判定对账后立项）、type_secret 占位符脱敏全链路、keep_alive 会话复用判定。

验证：守卫先红（ImportError）后绿 4；窄回归含 Obscura 守卫 7 passed `--noconftest` 标注；ruff F,E9 净。未验：CI 终态、全量 conftest、真浏览器、Windows 真机。
