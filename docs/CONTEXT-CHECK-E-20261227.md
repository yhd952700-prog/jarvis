# CONTEXT-CHECK-E 20261227

范围：上下文残留影子/隐形/一致性；a/b/c/d 已判定面未重做，探针只临时目录先实证。判定仍归唯一权威 `src/common/context_value.py`（影子折叠委托 `principal_names.shadow_fold_text`，secret 形委托 `session_value`）。

## 真缺陷与修复
1. 影子身份分裂：全角 key/principal/space 是规范身份旁的第二身份，facts/interests/relationships 双行，source 全角拼写照存。现 `judged_text_or_none`/`judged_principal_id`/`bounded_id` NFKC+Zs 折叠+空格收敛一身份，混排同形（`аdmin`）拒绝，café/中文/★/gpt-5.1 合法面保留；分隔拆分 secret 同判拒绝。
2. 保留/填充/无实质：全角 `role:`、`global_legacy`（含影子）、盲文空白后缀、非字符、纯标点照作 principal/space id。现 squashed 影子保留判定 + filler/非字符/实质判定拒绝；`human:` 不再是 space/tool id。
3. 影子词表：全角/ZWSP/同形 `lan` 读 local，藏住真来源。现 channel 影子折叠读真值，垃圾仍 local；device id 全角规范化。
4. 画像值重复/敏感变体：全角重复键后者胜，passphrase/pin/jwt/seed/mnemonic/private_key/api key/pass word 照存。现规范键首行胜，敏感段扩表 + 影子折叠分段判定丢弃（`author` 保留）；空格键仍是非 token 键不骑行。
5. evil 键/数字一致性：evil str 子类键跑 eq 钩子，-0.0/1e308 照骑画像与渲染。现 exact-str 键先判，-0.0 归一 0.0，float 界 1e15，epoch -0.0 归一。
6. 时间一致性：原文巨 int 时间戳崩 `float()`、evil float 钩子运行，画像 updated 早于 created 照呈现。现 exact 数值判定（界先判），updated 不早于 created 呈现。

## 验证
- 守卫 `tests/test_context_check_e_20261227.py` 先红 6 后绿 6 passed。
- 窄回归 context a–e + personal **53 passed / 3 红**为 AUDIT_DB_PATH noconftest 环境（d 批同红）；设临时 AUDIT_DB_PATH 后该 3 例所在类 6 passed（`--noconftest` 高载标注，终态以 CI 为准）。
- ruff F,E9 净；tests 零删除。

残留：存量坏行读面清洗/拒绝不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）。部署注意：全角身份今后规范化为一身份，保留名/纯标点 principal 与 space id 拒绝。未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号。
