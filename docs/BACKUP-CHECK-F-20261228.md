# BACKUP-CHECK-F 2026-12-28

范围：备份残留影子/命名空间身份、敏感键同义词、secret 文本、
evil 子类、未来时间戳、无界形状。backup a/b/c/d/e 已判定面未重做，
探针只临时目录先实证全中。判定仍归唯一权威
`src/common/backup_value.py`，命名空间委托 principal_names、
组件/Windows 别名委托 path_value、敏感键委托 auth_value、
secret 委托 session/audit，不另立副本。24 家嘲讽常开到变态真狠，
本批还账点：备份 id 换个拼写就是第二个、secret 换个键名就进元数据。

## 真缺陷与修复
1. backup_id 第二身份：`agent:alice`/`agent.alice`/`null`/
   `global_legacy`/`CON`/`con.txt`/尾点/ADS/百分号编码/影子字形/
   secret 与分隔拆分 secret 照骑；全角与裸名并存。现拒绝，
   全角折叠为一 id，café/中文保留；evil str 子类拒绝不崩。
2. 时间戳：远未来照读新鲜（保留/灾备永不陈旧）、巨 int 崩
   float()、-0.0 非规范。现 exact 类型、未来封顶 7 天、-0.0 归一。
3. checksum/说明文本 secret 与分隔拆分 secret 照骑，evil 子类崩。
   现拒绝/读空，正常校验和与中文说明保留。
4. 元数据敏感键同义词：apiKey/accessToken/pwd/全角键与
   secret/拆分 secret/影子值照骑，影子重复键并存，键值无界。
   现敏感键剥离、影子首写胜、键≤256 值≤4096 字；
   encryption_format 全角折叠认 age，author 保留。
5. exclude/manifest：CON/命名空间/secret 排除名照收，
   alice/ALICE/全角三份并存；manifest 影子重复路径后写胜、
   无界。现同身份判定去重，manifest 影子重复拒绝、封顶 10000。
6. 附带 exact 化：size/bool/kdf/json 容器子类与巨 int、空路径
   读 cwd（批内回归抓到）一并判定。

## 验证
守卫 `tests/test_backup_check_f_20261228.py` 先红 5 后绿 5；
窄回归 backup 各批+drill+recovery 55 passed（--noconftest，
高载标注，终态以 CI 为准）；tests 零删除。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）。
部署注意：命名空间/别名/影子备份 id 与排除名今后拒绝，
存量此类行读面跳过；远未来时间戳读无效。
未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号恢复。
