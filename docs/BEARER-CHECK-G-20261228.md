# BEARER-CHECK-G 20261228

Bearer 残留核查续批 g（接管停线 f；首批/b/d/e 已判定面未重做，
探针只临时目录假值先实证全中）。判定仍归唯一权威
`src/common/token_value.py`（`_placeholder_secret`，metrics
共享秘密与 HS 密钥同走；影子折叠委托 principal 权威）。

## 真缺陷与修复
1. 反向顺序串过 16 字符地板（`zyxwvutsrqponmlk`、
   `9876543210987654`、`poiuytrewqasdfgh`、`lkjhgfdsa1234567`、
   `fedcba9876543210`）：run 判定只认正向。现正反同判。
2. 键盘列走过地板（`1qaz2wsx3edc4rfv`、`qazwsxedcrfvtgby`、
   shifted `!QAZ@WSX#EDC$RFV`）：现列序入 run 表、shifted
   数字行 unshift 后同判。
3. 同形/全角/数学粗体弱词过地板（Cyrillic а 的 password、
   全角 password、𝐩𝐚𝐬𝐬𝐰𝐨𝐫𝐝 + 数字尾）：现判定拼写走
   principal shadow-fold。
4. 反写弱词过地板（`drowssap12345678`、双份）：现弱词正反
   拼写同判（计数/占半/字母核心框架）。
5. 十六进制顺序串过地板（`0123456789abcdef`）：现 hex 序
   入 run 表。

部署注意：上述形状的 metrics/HS 秘密今后读空/拒绝，须轮换随机。

## 验证
守卫 `tests/test_bearer_check_g_20261228.py` 先红 5 后绿 6；
窄回归 bearer 五批 25 passed / 1 红（首批 duplicate-header
稀疏树缺根模块 `error_types` 基线红，非本批引入）、
token-l+g 12 passed（`--noconftest` 高载标注，终态以 CI 为准）；
ruff F,E9 净；premerge 脚本不在稀疏树未跑如实；tests 零删除。
存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）。

未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号。
