# BEARER-CHECK-D 20261228

Bearer 残留核查续批 d（首批/b 已判定面未重做，探针只临时目录）。

## 真缺陷与修复
1. 纯标点 Bearer（`..`/`-._~`）字符集合法但非凭据，影子下一头有效令牌。现 `bearer_token_or_none` 要求至少一字母数字（唯一权威 `src/common/token_value.py`）。
2. 弱词+数字尾共享秘密（letmein/qwerty/admin/secret + 数字、leetspeak p@ssw0rd）过 16 字符地板。现剥数字/标点尾、un-leet 后核心弱词拒绝。部署注意：此类 metrics/HS 秘密须轮换随机。
3. 限流 `_identity` 用 `or` 链，垃圾私有头影子有效 Authorization 退 IP 桶，与 policy fall-through 不一致。现走 `extract_bearer_token` 三头。
4. 头像 SSE / a2a WS 垃圾 Authorization 影子 `?token=` 兜底。现 Authorization 判定无效时才用 query 兜底。

## 验证
守卫 `tests/test_bearer_check_d_20261228.py` 先红 5 后绿 5；窄回归 bearer 三批 14 passed / 1 红 stash 基线同红（稀疏树缺 error_types，`--noconftest` 高载标注，终态以 CI 为准）；ruff F,E9 净；tests 零删除。存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）。

未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号/真 WS/SSE 客户端。
