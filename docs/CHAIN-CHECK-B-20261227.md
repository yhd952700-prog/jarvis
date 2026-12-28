# CHAIN-CHECK-B 20261227

链条核查续批 b：影子/隐形/一致性残留形状。首批
（alg/version/data/illegal-JSON/mixin/delegation）已判定面
未重做，探针只临时目录先实证全中。判定仍归唯一权威
`src/common/chain_value.py`，影子折叠委托
`principal_names.shadow_fold_text`，secret 判定委托
`session_value.secret_shaped_text`。

## 真缺陷与修复

1. **影子身份分裂**：全角/NFD/NBSP/多空格 id 是规范身份
   旁的第二身份，绕委派环/自派/跨 Space 相等判定；混排
   同形（`аdmin`）、零宽/填充后缀、纯标点、保留拼写
   （`role:`/`principal:`/`human:`/`global_legacy`/
   `__unassigned__` 含全角影子）、secret 形照作 id，超长
   id 截断碰撞。现 NFKC 一身份、空格收敛，同形/填充/
   无实质/保留/secret/超长拒绝；café/中文合法面保留。
2. **链无界/重复**：chain 100000 项全物化、重复 id 双行。
   现 exact 容器、扫描有界 10000、规范去重（截断后长度
   仍远超委派深度上限，深度判定 fail-closed）。
3. **摘要尾换行/evil 钩子/错误回显**：`digest+"\n"` 照作
   prev_hash 第二拼写（`$` 锚怪癖），evil str 子类 strip
   伪造算法与 id，`compute_hash` 异常回显原始声明值
   （secret 形垃圾骑行）。现 fullmatch、exact str、异常
   不回显。
4. **记录一致性/影子键**：-0.0 与 0.0 规范形不一致，
   非字符键、影子 `prev_hash` 键、折叠重复键（`a`/`ａ`）
   照进记录，巨 int/兆字节字符串照骑。现规范副本
   -0.0 归一、影子重复/隐形键拒绝、int 64 位界、
   字符预算。
5. **evil/DAG 无界**：evil dict items 钩子崩判定，共享
   DAG 22 层展开约 10 秒挂死。现 exact 类型、节点/
   字符预算，超限整份拒绝。
6. **文本 secret 呈现**：goal/error 文本 secret 与分隔
   拆分 secret 照呈现。现同判读空，合法文本保留。

## 验证

守卫 `tests/test_chain_check_b_20261227.py` 先红 6 后绿
6 passed；窄回归 chain 首批/b + delegate 三批 +
hash-chain p08/shared-registry + audit-chain-check
**45 passed**（`--noconftest` 高载标注，终态以 CI 为准；
`tests/ai/test_delegation_registry.py` 稀疏树缺 conftest
路径收集失败，如实标注）；ruff F,E9 净；tests 零删除。

## 残留

存量坏行读面清洗不回写不删（Hughes 已批删，须备份+
清单+CI 绿轮，本线未删数据）。部署注意：含 -0.0 的
存量记录规范形归一后旧哈希不再匹配（一致性修正）；
保留/secret/纯标点 id 今后拒绝。未验：CI 终态、全量
conftest、常驻旧树、Windows 真机、真账号委派。
