# EXPORT-CHECK-G 2026-12-27

导出残留面核查（export a–f/portable/org/distill/employee/audit/
finance/health/GDPR 已判定面未重做，探针只临时目录先实证）。

## 真缺陷与修复

1. **工作流定义导出原始深拷贝**：节点 config 的
   `api_key`/`auth_token`、secret 形变量值、NaN、垃圾
   `schema_version`、`space_id` 绑定全随导出走；存量定义非
   dict 时 `.pop`/`.get` 裸崩。现走唯一权威
   `export_value.judged_workflow_export`：非 dict 读空定义、
   owner/created_by/space_id 不随导出、敏感键与 secret 形值
   剥离、schema 只认真 int 有界（垃圾读 1）。
2. **成本导出落盘跟随符号链接**：`export_to_file` 直写
   `write_text`，预置 symlink 时覆写链接目标文件；坏格式先
   建目录再报错（副作用）；目录路径裸 `IsADirectoryError`；
   evil str 子类 `strip/lower` 钩子可伪造格式。现格式 exact
   str 先判定（坏格式零副作用），路径判定与原子落盘走
   atomic 唯一权威，symlink 整体替换不跟随，目录读中性
   `ValueError`。
3. **清洗权威残留**：`auth_token`/`client_secret`/
   `privateKey`/`accessToken` 等拼写敏感键骑行，良性键下
   secret 形值骑行，dict 键数/文本无界，代理字符写出不可
   编码 JSON，evil int/dict 子类钩子照跑。现敏感键归一化
   （去分隔符+后缀）判定、secret 形值委托
   `redaction.contains_secret` 分块扫描剥离（整段长 token
   二次方正则封顶）、exact 类型判定、键 1000/文本 100000
   封顶、代理字符替换。行表/id 集/账号/产物等判定同步
   exact 化并封顶。

## 验证

- 守卫先红（ImportError/探针实证）后绿 3 passed。
- 窄回归前批 export a–f + org-export + cost-check-d 抽临时
  目录跑：41 passed / 6 红为稀疏树缺 `error_types` 既有
  环境（stash 基线同红，`--noconftest` 高载标注，终态以
  CI 为准）。
- 存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿
  轮，本线未删数据）。

未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、
真账号。
