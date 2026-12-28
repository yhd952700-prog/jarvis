# BEARER-CHECK-E 20261228

Bearer 残留核查续批 e（首批/b/d 已判定面未重做，探针只临时目录假值）。
判定仍归唯一权威 `src/common/token_value.py`（`_placeholder_secret`，
metrics 共享秘密与 HS 密钥同走，key_value 消费不另立副本）。

## 真缺陷与修复
1. 弱词加前缀/数字框过 16 字符地板（`xxxpassword1234567`、
   `2024password2024x`）：旧判定只剥尾。现字母核心（原文+un-leet）
   含弱词且框架 ≤4 字符即占位拒绝。
2. 常见弱词缺口（welcome/iloveyou/sunshine/monkey/dragon/jarvis 等
   +数字尾照过）：弱词表补齐常见词与产品名。
3. 分隔符键盘跑（`qwerty-uiop-asdf-gh`、`abcd-efgh-ijkl-mnop`）
   绕过 run 判定：run/弱词改在去分隔符拼写上判。
4. leet+分隔重复（`p@ssw0rd-p@ssw0rd-x`）绕过重复计数：
   un-leet 去分隔后计数。
5. 周期 >32 平铺（39 字符单元两遍）过旧周期上限：
   最小周期 doubled-find O(n) 全周期判定。

部署注意：上述形状的 metrics/HS 秘密今后读空/拒绝，须轮换随机。

## 验证
守卫 `tests/test_bearer_check_e_20261228.py` 先红 5 后绿 5；
窄回归 bearer 四批 20 passed（`--noconftest` 高载标注，终态以 CI 为准）；
ruff F,E9 见 journal；tests 零删除。存量坏行不回写不删
（Hughes 已批删，须备份+清单+CI 绿轮）。

未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号。
