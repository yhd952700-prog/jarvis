# REDACTION-CHECK-D 20261227

脱敏核查续批 d（REDACTION_VERSION 18→19，升版触发旧日志重扫）。
唯一权威 `src/common/redaction.py`；自检 `_LEAK_FEATURES` 独立补 YAML 面，
归一层（同形/插入/编码）脱敏与自检共用既有 `_normalize_evasion`。

## 真缺陷（探针临时目录实证，三面全漏且自检假干净）

1. 同形字标签：西里尔/希腊字母冒充拉丁拼 `password/api_key/token/secret`
   （pаssword 等）。现与 ASCII 字母相邻时折叠，纯俄文/希腊文不动。
2. 隐形插入标签：组合标记、tag 字符、变体选择符（FE00–FE0F 与补充区）、
   Zl/Zp、bidi 控制插入标签内。现 ASCII 字母数字之间剥离，
   emoji 变体选择符与词尾重音保留。
3. 编码标签/分隔符：`pass%77ord`、`pass&#119;ord`、`password&#61;`、
   `pass\u0077ord`、`pass\x77ord`。现只解与字母相邻的 ASCII
   字母数字与 `=:`，`%20`/`&#169;`/孤立转义不动。
4. YAML 块标量：`password: |` / `api_key: >-` 后缩进多行值整段残留
   （kv 只吃 `|`）。现整块吃掉，后续键保留；自检独立同判。
5. `pass word=` 分写标签。现 kv 与自检同认。
6. 结构化同形键名：`redact_secrets({"pаssword": ...})` 明文骑行。
   现 `_key_tokens` 先过规避归一同判。

## 验证

守卫 `tests/test_redaction_check_d_20261227.py` 先红 5 后绿 6 passed
（含合法保留：俄文/café/emoji/`%20`/`&#169;`/password is incorrect）。
窄回归 redaction 首批/20261227/c + leak 首批/b/c + pii-c + 本批
41 passed（`--noconftest` 高载标注；pii 首批/b 稀疏树缺
`error_types` 未收集，终态以 CI 为准）。ruff F,E9 净。tests 零删除。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）。
未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号。
