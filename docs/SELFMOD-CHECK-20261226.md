# SELFMOD-CHECK 2026-12-26
唯一权威 src/common/selfmod_value.py（路径判定委托 policy_value，caps 委托 ledger_value）。
真缺陷：allow_promote="false" 真值开合入；is_root="false" 读 Owner；phase1 allowlist 收 ../ 穿越与 xlocales 子串文案目录；容器 edit path repr 进提案文件名；2MB 内容绕 1MB 文件上限；RunResult rc=False 读通过、裸串命令逐字拆；证据 extra 覆盖 result=PASS、edits 裸串崩；备份 manifest/entries 垃圾崩、existed="false" 真值；_public proposal_id 恒 None、edits 裸串崩；title/approver 容器崩；limits/max 垃圾照收。
修复：只有真 True 同意；canonical 路径+段判定；edit/command/evidence/backup 形状判定；新内容字节上限；保留键不可覆盖；读面清洗不崩。
残留：存量坏行读面清洗不回写（删数据待 Hughes 批）；真账号/常驻旧树/CI 终态未验。

## 续批 b（同日）
残留面 gates/generator：G13 approver 容器照批、approvals 裸串崩；G11 manifest 裸串崩、fingerprint 容器照过、未知字段 repr；validate_snapshot manifest/entries 垃圾崩、existed="false"/无 sha 照过；GateReport result 调用方断言 PASS（有 fail 门也 PASS）、垃圾直构崩；_gate_from_commands 空命令真空通过、空 command 崩；CommandResult 裸串逐字拆；parse_test_counts 超长数字崩；空 diff 前端改判 minor 自动；run_gates edits 裸串崩；Finding.from_dict 容器 str() 骑行、paths 裸串逐字拆、auto_eligible="false" 真值。
修复：判定扩唯一权威 selfmod_value（approver_present/input_manifest_problems/gate_status/duration/finding_*，backup existed 须真 sha256 hex），gates/generator 委托；result 派生不采信断言；空命令/空 diff fail-closed。
