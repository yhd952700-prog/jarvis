# COMPAT-CHECK-B 2026-12-28

兼容残留新形状续批；compat 首批、env-check、version/upgrade/api
已判定面不重做。判定仍归唯一权威 `src/common/compat_value.py`
（影子前缀折叠、secret 委托 distill、身份形状委托 principal、
版本委托 version_value），不另立副本。

## 真缺陷与修复（探针先实证）

1. **改名影子/反向回退**：`Jarvis.foo`/全角配置键与 `jarvis_foo`
   环境名是第二身份照被无视，旧键查新值永不回退，裸前缀
   `JARVIS_` 照映射，旧名 `LIUHAO_ALLOW_DATA_DOWNGRADE` 不读。
   现影子前缀折规范形、双向 counterpart、存储影子键同身份、
   裸前缀拒绝、降级开关旧名回退。
2. **文件冒充目录**：新目录是文件照返回作数据目录，基路径文件
   照拼子目录，旧主目录子段 ADS/CON/尾点照收。现文件跳过到旧
   目录、双文件拒绝、子段委托 principal 形状/边缘/保留名。
3. **finding/report 篡改**：level 篡改成字符串后 REFUSE 从
   blockers 消失、to_dict 崩，data 篡改 secret 照骑，空
   findings 读 DIRECT，schema 0 照收，未知 action 照收，secret
   detail 照骑。现每读面重判定、空报告拒绝、schema 真版本、
   action 白名单、文本 secret/bidi/evil 子类拒绝。
4. **假备份授权删标记**：不存在的 backup_dir 让高版本标记读
   DOWNGRADE 删标记，不存在数据目录全 DIRECT。现备份须真目录
   且非自指，否则按无备份 REFUSE；数据目录不存在拒绝评估。
5. **app.env 旧名/影子键/坏编码**：`LIUHAO_JWT_SECRET` 与小写
   影子键包裹照读 DIRECT，坏 UTF-8 崩评估与启动门禁。现有界
   读取、读不懂 REFUSE/最低版本候选 fail-closed、键折叠判定；
   降级明文换行注入 env 行（如伪造降级开关）写前拒绝，
   符号链接拒绝写穿。
6. **审计/向量假 0**：路径含 `?` 时 sqlite URI 计数静默 0、
   keyed 行消失、门禁 fail-open；向量维度垃圾/重复照 DIRECT
   且原文骑行。现 URI 转义、读不懂读 None 并 REFUSE/候选，
   维度规范正整数、冲突拒绝。
7. **标记/门禁/矩阵**：updated_at 垃圾/未来照收，marker_path
   容器裸崩，gate evil action 与 ok/action 不一致照骑、篡改
   to_dict 照骑，矩阵 min_version 垃圾、markdown 链接注入。
   现时间戳真判定、路径判定、gate exact+一致+重判定、矩阵
   版本判定与链接转义、verdict 只认 exact True。

## 验证

守卫先红 9 后绿 9；窄回归 compat 首批 + rollback-data-compat +
legacy-env + dual-compat-matrix + migration-compat 51 passed，
env-check + rollback guards + key-format 23 passed
（`--noconftest` 高载标注，终态以 CI 为准；apply-rollback
8 红为稀疏树缺 Go 引擎二进制基线）；ruff F,E9 净。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）。
部署注意：影子改名拼写今后折规范身份，空 findings 报告拒绝，
不存在备份不再授权降级，app.env 读不懂今后拒绝启动/回滚。
未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号。
