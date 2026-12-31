# SCORE-CHECK-D 20261228

评分残留新形状（score 首批/b/c 已判定面未重做）。探针只临时目录
先实证全中。判定仍归唯一权威 `src/common/score_value.py`
（命名空间委托 principal、非 ASCII 分隔委托 grant、标注委托
profile、leet 影子委托 retention、PII 键委托 redaction、
明文字段委托 privacy、bank/pin 标注委托 mascot，不另立副本）。
24 家嘲讽按 Hughes 令常开到变态真狠。

## 真缺陷与修复

1. **命名空间/leet 保留/包裹变体身份照骑**：
   `human密alice`/`role😀alice`/`subject:alice`/`login:alice`/
   `nu11`/`n0ne`/`undef1ned`/`gl0bal_legacy`/`alice•`/`«alice»`
   照作 feedback/entry id 与裸名并存。现拒绝；裸邮箱/café/
   `llama3:8b`/`read:docs`/`AT&T`/`alice密bob`/mary-ann/
   token_count 保留。`account:` 按 principal 定版保留
   （kernel 规范名）。
2. **标注 PII/同义词 secret/leet 敏感身份照骑**：
   `身份证号-<号码>`/`magic_link-<值>`/`passw0rd`。现拒绝。
3. **标注 token 照骑 critique 文本**：
   `magic_link-<值>`/`invite_code-<值>`/
   `bank_account-<数字>`/`pin code 1234`/`passw0rd`。现
   token 级委托拒绝；`password manager notes`/
   `token count 5`/`credit score explained`/
   `a=20b, fish & chips` 散文保留。
4. **metadata PII/leet 键与影子重复键照骑**：
   `voter_id`/`credit_score`/`身份证号`/`alarm_code`/
   `passw0rd`，及 `4uthor` 旁 `author` 双存。现拒绝；
   author/token_count 保留。

## 验证

守卫 `tests/test_score_check_d_20261228.py` 先红 5 后绿 5；
窄回归 score 首批/b/c/d 18 passed / 1 红（score-b 引擎
journal 内容 `Improving based on N suggestions` 被基线
org/auth split-secret 误判，基线模块同拒，非本批引入；
critique/reflect 同源 5 红同因）；`--noconftest` 高载标注，
终态以 CI 为准；ruff F,E9 净；premerge 脚本不在稀疏树
未跑如实；tests 零删除。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）；overall 无维度分数既有 API
形状待 Hughes 定，未自创门槛。部署注意：上述拼写今后
拒绝。未验：CI 终态、全量 conftest、常驻旧树、Windows
真机、真模型。
