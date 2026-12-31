# MODEL-CHECK-F 20261227

范围：model 残留 exact/secret/无界/一致性形状；model a/b/c（registry/pick/reference）、d（discovery verdict/envelope）、e（exact/secret label/tags/benchmarks/cost/datetime/price/discovery/params）、discovery-e（嵌入 IPv4/隐形影子）已判定面未重做。探针只临时目录先实证全中。判定仍归唯一权威 `src/common/model_value.py`（secret 形委托 `session_value.secret_shaped_text`，形状委托 `catalog_value`）。

## 真缺陷与修复
1. 影子拼写身份分裂：NBSP/表意空格拼写的 model id/tag 与普通空格形是两个身份，非字符（U+FDD0–FDEF、U+FFFE/FFFF）与纯组合标记/纯 ZWJ 照进 id/version。现 `_label` Zs 折叠+空白收敛、非字符与无基字标记拒绝、空格拆开的 secret 形 compact 后仍拒绝；ZWJ emoji 与 ZWNJ 合法名保留。
2. status 影子复活：`disabled`+ZWSP、`DISABLED` 此前读 active，停用模型回路由。现可识别影子拼写（去 Cf/Zs+casefold）读其真状态；存量垃圾读 active 的已判定契约保留。
3. benchmarks 影子覆写/负分：NFC/NFD 与 NBSP 规范化重复键后者覆写先行分数，负分照收。现首行胜、负分拒绝。
4. verdict evil-eq 残留字段：reference error、plan base_source、timeout kind、pick savings kind 的 evil-eq 对象造相等过门（plan 返回别名含 evil 对象）；provider 影子拼写（`ollama`+ZWSP）绕 ollama/google 规则；difficulty 垃圾静默读 hard。现全 exact str、provider 须判定标签原样、difficulty 只认 light/hard/pinned。
5. params NBSP 插入 secret：`sk-`+NBSP+长串绕 exact 脱敏进 IPC。现去 Zs compact 后 secret 形整份 fail-closed。
6. datetime 假形状：裸日期与 0001 年古代戳照作注册时间戳。现须带时间成分且年份 ≥2000（未来拒已判定保留）。

## 验证
守卫 `tests/test_model_check_f_20261227.py` 先红 5 后绿 5；窄回归 model a/b/c/d/e/f + discovery guards/d/e 70 passed（`--noconftest` 高载标注，终态以 CI 为准）；ruff F,E9 净；premerge 脚本不在稀疏树未跑如实；tests 零删除（一处 status 口径按既有守卫契约收敛为影子拼写识别，未改既有测试）。

残留：存量坏行读面清洗/跳过不回写不删（Hughes 已批删，须备份+清单+CI 绿轮，本线未删数据）。未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真 provider 账号。
