# RECORD-CHECK-B 2026-12-27 记录核查续批 b

范围：记录残留影子/隐形/一致性形状。record 首批（space_records/
space_audit kind 换行注入、绑参崩、blob 崩 JSON、读面无界）不重做；
探针只临时目录先实证全中。判定仍归唯一权威
`src/common/record_value.py`（影子折叠委托
`principal_names.shadow_fold_text`，secret 判定委托
`session_value.secret_shaped_text`），store 只消费。

## 真缺陷与修复
1. **影子空间分裂**：全角 space_id 过 `get_space`（折叠）却以影子
   拼写落 `space_records`/`space_audit`，canonical 读面看不见；
   全角 kind 是第二 kind、审计动作影子拼写。现 kind/id NFKC
   规范一拼写（NFD 同），写读同身份。
2. **保留/secret/隐形/无实质 token**：`role:`/`principal:`（含全角
   影子）、`global_legacy`/`__unassigned__`、secret 形（含空格拆分）、
   非字符 U+FDD0/U+FFFE、盲文空白/韩文填充后缀、纯标点 `!!!`
   照作 kind/id。现拒绝；café/★ 合法面、空 id 读未设保留。
3. **evil/无界扫描**：evil str 子类 strip 造 kind、兆字节填充整段
   strip 扫描。现 exact str、原始长度 4096 先判，适度填充合法名
   仍规范读。
4. **payload 隐形形状**：非字符、Zl/Zp、CGJ、 stray 变体选择符
   照骑。现拒绝；多行 JSON、emoji 变体选择符（❤️）保留。
5. **读面一致性**：巨 int epoch 崩 `float()`、2100 未来戳钉鲜、
   -0.0 非规范、secret/无实质 identity 字段原样回吐、兆字节存量
   payload 整段骑 JSON、evil 键 eq 钩子崩。现 epoch 判定
   （未来 >now+300s 读 None）、-0.0 归一、identity/kind/action
   复判或读 ""、payload 读界 1M（写界 100k 不变，存量略超写界的
   wall payload 仍可解析）、exact-str 键视图、影子字段键丢弃。

## 验证
- 守卫 `tests/test_record_check_b_20261227.py` 先红 5 后绿 5。
- 窄回归 record 首批+b+wall 首批 12 passed；member-f/space-b/
  company-b/share-c 22 passed（`--noconftest` 高载标注，终态以
  CI 为准）。ruff F,E9 净。tests 零删除。

残留：存量坏行读面清洗不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。部署注意：未来 created_at 读 None；
保留名/secret 形/pure 标点 kind 与 id 今后拒绝。
如实未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号。
