# DEFINITION-CHECK-B 2026-12-28

范围：定义残留新形状；definition 首批已判定面未重做，探针只临时目录先实证全中。判定仍归唯一权威 `src/common/definition_value.py`（影子词委托 retention、明文字段委托 privacy，不另立副本）。24 家嘲讽按 Hughes 令常开到变态真狠，本批还账点：包裹/leet 枚举读幻影、同义词敏感键照骑、大小写双码。

真缺陷与修复：
1. 包裹/leet 枚举读幻影：`[HIGH]`/`h1gh`/`HIGH。`/`«auth»`/`4uth` 读未知跌回默认。现影子词委托 retention（1 双义第二候选）读真词，垃圾仍默认。
2. 同义词/leet 敏感键照骑：`magic_link`/`passw0rd`/`invite_code`/`reset_code` 照骑 variables/params/details，影子重复键 `4uthor` 旁 `author` 双存。现委托 privacy 明文字段丢弃、影子一身份 first-wins；author/token_count/通用 key/value 保留。
3. outcome 深层照骑：nodes/edges/triggers 内 `api_key`/`token`/`magic_link`、description secret 文本、enabled 垃圾 `[true]` 照骑存储。现深清洗+name/description/enabled 判定。
4. 大小写双码+包裹查 miss：`A_CODE`/`a_code` 两身份，`[A_CODE]` 查不到。现一身份（影子词委托），包裹查读真码、create_error 回规范码，register_many 同判原子。
5. 篡改 evil dict 子类 `_definitions` 致 count/list/to_dict 崩并抛 secret。现 exact dict 才读，余读空。

验证：守卫 `tests/test_definition_check_b_20261228.py` 先红 5 后绿 5；窄回归 definition 首批/b+error_codes_comprehensive+errorcode+dual workflow definition+registry-l **70 passed**（`--noconftest` 高载标注，终态以 CI 为准；通用 key 误伤配套修正后复绿）；ruff F,E9 净；premerge 脚本不在稀疏树未跑如实；tests 零删除。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮，本线未删数据）。部署注意：上述拼写今后拒绝/丢弃/读真词，大小写码只算一份。
未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号。
