# SHADOW-CHECK 20261227

范围：shadow 残留面——shadow principal 存量读面（_persistence）+
gateway chat 影子历史键候选；migration-check-c（shadow_migrate）、
principal sweep3 已判定面未重做，探针只临时目录先实证。

真缺陷与修复（判定唯一权威 migration_value.superior_flag +
mutex_value.clean_key_part，不另立副本）
1. sqlite load_accounts 先 bool(row) 再判定：存量 'false'/'yes'/2/-1
   文本/数值 bool 读 True，翻转合法化。现原样单元格交判定 normalize。
2. 字段缺失默认授予：normalize/canonical 缺省 True、schema
   DEFAULT 1，与 _accounts 缺失=False 不一致，开关已移除仍默认开。
   现缺失/垃圾读 False，只有 exact True/整数 1 授予；新表 DEFAULT 0。
   _coerce_bool_int 改委托 superior_flag 唯一权威。
3. 影子历史键垃圾形状：容器 session 拼 repr 键（secret 骑行）、
   十万字照收、evil str 钩子崩且 secret 外抛、None 读 'None' 键；
   垃圾/空白 principal 回落旧全局键 jarvis-{session} 读根历史。
   现 session/principal 同 _session_key 判定，只有 principal=None
   是全局视图，垃圾零候选 fail-closed，resolve 中性 ValueError。

验证：守卫先红 4 后绿 4 passed；窄回归守卫+identity-check+
principal-sweep3+migration-c+shadow-migrate 25 passed / 10 红，
其中 sweep3+shadow-migrate 9 红 stash 对照同红（稀疏树缺 sidecar
既有环境），--noconftest 高载标注，终态以 CI 为准；ruff F,E9 净。

残留：存量坏行读面清洗不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮）；缺字段旧行 tag 按旧缺省 True 签的，配密钥时完整性拒收
fail-closed。未验：CI 终态、全量 conftest、常驻旧树、真 sidecar、
Windows 真机、真账号。
