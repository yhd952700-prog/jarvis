# INDEX-CHECK-B 2026-12-27（索引核查续批 b）

范围：索引残留面——`index_value` exact 形状/有界迭代/指纹/meta、
全文索引 root/指纹/meta 文件/组一致/查询、产物索引错误回吐/
主键碰撞/存量呈现/对账有界。index-check 20261226 与
search-check-e 已判定面不重做。判定唯一权威仍
`src/common/index_value.py`（新增 fingerprint_text_or_none /
judged_index_meta / recorded_at_or_empty / query_text_or_none /
path_text_or_none），secret 形态委托 redaction、严格 JSON
委托 atomic_value，不另立副本。

## 真缺陷与修复

1. **evil 子类钩子照跑**：EvilStr.strip 返回 secret 作
   task_name/source/path_key、EvilInt 比较钩子让巨 seq 过关、
   evil body 切片/evil dict.get 把 secret 塞进索引文档。
   现全 exact 类型判定，钩子永不运行。
2. **无界迭代挂死**：validated_index_docs / fingerprint
   parts 无限生成器永不结束、evil 迭代器原文上抛。现有界
   扫描（文档 1,000,000 / 指纹部件 10,000），垃圾中性拒绝。
3. **指纹巨 int 裸崩 + 巨文本**：`10**100000` str() 转换限
   裸崩、5MB 文本部件照哈希。现 int 量级封顶、文本部件
   封顶 100,000、exact 类型。
4. **meta secret 骑行 + 无界**：api_key/secret 形值原样进
   meta 文件、5000 条目照收、`documents="false"` 可冒充
   计数。现 secret 键/形丢弃、条目封顶 64、documents 只认
   非负 exact int。
5. **meta 文件篡改照信**：重复键翻 fingerprint、secret/
   未知键进呈现、5MB meta 全量读。现有界（64KiB）严格
   JSON（重复键拒绝）+ allowlist 判定呈现，scope 不符丢弃。
6. **指纹垃圾照存**：换行/secret/evil 长串 fingerprint 进
   meta。现 exact 有界 token 判定，引擎加载前拒绝。
7. **组不一致幽灵文档**：upsert_group 的文档 group_id 与
   目标组不一致照写，删组后残留幽灵命中。现写前判定拒绝。
8. **evil PathLike 重定向 + 查询钩子**：__fspath__ 把索引
   目录指到任意处、evil/20 万字 query 进分词。现 root 只认
   exact str/真 pathlib，query exact 有界。
9. **错误回吐 secret**：verify/workspace/path 错误 repr
   原样回吐容器 secret。现中性错误零回吐。
10. **主键碰撞假成功**：存量行 squat 确定性 artifact_id 时
    INSERT OR IGNORE 后把另一路径记录当本次写入返回。现
    回读须 workspace/path/version 全对账，否则拒绝。
11. **存量呈现骑行**：recorded_at secret 形文本原样呈现。
    现只认 ISO 形，垃圾读空。
12. **对账无界/重复键**：journal 无界扫描、goal 文件重复
    键静默后者胜、5000 重复 artifacts 逐条记账。现扫描
    封顶 100,000、goal 文件 16MiB 严格 JSON、组内去重。

## 验证

守卫 `tests/test_index_check_b_20261227.py` 先红 6 后绿 6；
窄回归守卫+index 首批+search-e+artifact index 30 passed
（`--noconftest` 高载标注，终态以 CI 为准）；ruff F,E9 净。

## 登记残留

- 存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）。
- tantivy 本机未安装，引擎内真检索/真写未验；形状判定在
  引擎加载前完成。
- CI 终态、全量 conftest、常驻旧树、Windows 真机未验。
