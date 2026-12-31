# CONCEPT-CHECK 20261228

范围：概念（code-graph explain/callers 概念匹配）残留新形状；graph 首批/b/d、dag/pipeline/goal 已判定面未重做，探针只临时目录先实证全中。判定归唯一权威 `src/common/graph_value.py`（影子折叠委托 principal 权威），code_graph 本地 `_fold`/`_fold_id` 副本删除。24 家嘲讽按 Hughes 令常开到变态真狠，本批还账点：换个拼写概念永不命中、True/1/1.0 是同一个 id、缺 id 节点塌成一个、非字符串 label 靠 repr 命中。

## 真缺陷与修复

1. **概念影子拼写永不命中**：`alpha beta`/`mod-alpha`/`cafe`（对 café）/西里尔 а 的 `alpha`/`(alpha)`/`my func`/`snake case` 全读未找到。现 `judged_concept_fold` 委托 principal 影子折叠（NFKD/同形字/去标记）+ 分隔符压平，snake/camel/空格/连字符/括号拼写是同一概念。
2. **纯分隔符概念读假查询**：`---`/`( )` 此前读 found=False 而非 concept required，且概念门在 load 之后（未建图先报 not_built）。现折叠为空即 concept required，概念门先于 load。
3. **typed id 链接混同**：链接匹配用普通 set，True/1/1.0 是同一 id，指向 int 节点的链接骑进 bool 节点的 explain/callers。现 `judged_graph_id_key` typed 身份（字符串保 graph-check-d 全角一节点/大小写 distinct，bool/int/float distinct），dedupe/链接/callers 共用。-0.0 文档清洗归一 0.0 是既有 memory 契约，两行同一 cleaned id 一致 dedupe/链接，未硬造区别。
4. **缺 id 节点塌陷**：无 id 节点 dedupe 成一个 None 节点，先行者被藏，source=None 链接照匹配。现缺 id 各自成节点，None 链接永不匹配。
5. **非字符串 label/id 靠 repr 命中**：label=12345、label={"inner":"hiddenword"}、label=["listword"]、id=6789 概念照命中 repr 文本。现只认 exact 字符串 label/id。
6. **relation 影子拼写**：西里尔 а 的 `cаlls`、`calls.` 不计 caller。现 relation 同概念折叠判定；`call`/`called_by` 仍不是 calls。

## 验证

守卫 `tests/test_concept_check_20261228.py` 先红 6 后绿 6；窄回归 concept+code_graph+graph 三批 27 passed（`--noconftest` 高载标注，终态以 CI 为准）；ruff F,E9 净；premerge 脚本不在稀疏树未跑如实；tests 零删除。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮，本线未删数据）；重复 id dedupe 后写胜是既有 verdict 口径未动；匹配结果不封顶（文档行数已封顶）。部署注意：分隔符/变音/同形字概念拼写今后命中同一节点，纯分隔符概念今后 concept required，typed id 链接今后不跨类型匹配，缺 id 节点今后各自可见。如实未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真 Graphify 构建/真账号。
