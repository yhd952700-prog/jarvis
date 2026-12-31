# REGISTRY-CHECK-J 20261227

注册表残留面续批 j：影子/隐形/一致性形状。registry a–i
已判定面未重做，探针只临时目录先实证全中。判定仍归唯一
权威 `src/common/registry_value.py`（影子折叠委托
`principal_names.shadow_fold_text`）。

## 真缺陷与修复

1. **影子身份分裂**：全角拼写是第二个注册名/错误码，西里尔
   同形混排（`аdmin`）照作影子身份，5000 空格填充的合法名
   被原始长度误杀。现身份 NFKC 规范一拼写、混排同形拒绝、
   原始扫描有界 8192；纯非拉丁名与 café 合法面保留。
2. **保留拼写冒充/无实质/填充字**：`role:`/`principal:`/
   `human:`（含全角影子）、`global_legacy`/`__unassigned__`
   照作注册名，纯标点 `!!!`、盲文空白/韩文填充/对象替换符
   后缀照进身份与正文。现 squashed 影子判定拒绝、须字母/
   数字/符号实质（★ 保留）、填充字拒绝。
3. **分隔拆分 secret**：`sk-|<token>`/`sk-:<token>` 绕空格
   compact 扫描照进注册名与正文。现去分隔符/组合标记
   compact + 相邻 token 窗口同判（整文 compact 粘前词漏判
   已修），良性 `docs/guide: intro` 保留。
4. **verdict/params 一致性**：merge 两 id 同 item_index 照收，
   deleted 重复 token 照收，num-fact -0.0 非规范。现重复
   item_index/deleted 拒绝、-0.0 归一 0.0。
5. **egress 误杀/披露影子**：`[::1]:8080` 括号 IPv6 带端口
   被误拒（loopback 读假），`docs/A.md` 与 `docs/a.md`
   大小写变体双披露。现括号主机+端口判定、披露按
   casefold 规范去重保首拼写。

## 验证

守卫 `tests/test_registry_check_j_20261227.py` 先红 5 后绿
5 passed；窄回归 registry 全批+definition/errorcode/
egress-d/migration 三批 **78 passed**（`--noconftest` 高载
标注，终态以 CI 为准）；ruff F,E9 净；premerge 脚本不在
稀疏树未跑如实；tests 零删除。

残留：存量坏行读面清洗/拒绝不回写不删（Hughes 已批删，须
备份+清单+CI 绿轮，本线未删数据）。如实未验：CI 终态、
全量 conftest、常驻旧树、Windows 真机、真账号。
