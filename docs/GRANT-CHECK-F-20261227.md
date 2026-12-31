# GRANT-CHECK-F 2026-12-27

授权残留 exact/secret/无界核查续批 f。探针只临时目录先实证全中，
判定归唯一权威 `src/common/grant_value.py`（audit 文本委托
`capability_value.audit_text_or_none`，主体归一/保留名委托
`principal_names`，secret 形委托 `session_value.secret_shaped_text`）。

## 真缺陷与修复
1. **reason/evidence 隐形与控制字符骑行**：本地 `_bad_audit_text`
   只拒 Cf，是第二套弱判定——Zl/Zp/CGJ 与 ESC/BEL 控制序列原样进
   审计记录。现删第二判定，委托 audit 唯一权威；evidence 另拒
   换行/制表（伪造日志行）与变体选择符（IP/UA 单行）。
2. **consent_map 无界扫描**：存量 20 万条 map 每次读整表判定
   （实测约 9.2s secret 扫描），输出亦无界。现有界扫描
   `MAX_CONSENT_MAP_ITEMS=10000`；`human:alice`/`alice` 折叠同一
   opt-out 身份，保留名键丢弃。
3. **actor/grant ids 保留名与影子拼写**：`role:admin`（Casbin
   角色主体）、`principal:alice`、`__unassigned__` 可作 grant
   actor / 可见 Bot / 授权用户；`human:alice` 与 `alice`、NFC 与
   NFD 是两个身份。现 `grant_id_or_none` 经 principal 权威归一
   并拒保留名，actor 同判；通配 `*`、uuid、版本号、purpose
   合法面保留。

## 验证
守卫 `tests/test_grant_check_f_20261227.py` 先红 5 后绿 5。
窄回归与 ruff/premerge 见 journal（`--noconftest` 高载标注，
终态以 CI 为准）。

残留：存量坏行读面清洗/跳过不回写不删（Hughes 已批删，须
备份+清单+CI 绿轮，本线未删数据）。未验：CI 终态、全量
conftest、常驻旧树、Windows 真机、真账号。
