# UPGRADE-CHECK 20261226

新唯一权威 `src/common/upgrade_value.py`（sha256/size/signature
判定委托 download_value）；download/version 已覆盖面未重做，
探针先实证。

## 真缺陷与修复
1. **假签名验证**：`signature_verified="false"` 真值读，自动更新
   策略门 bool() 放行未签名包；DownloadResult/ApplyResult/
   DataGuardReport/CheckResult 假值旗标原样骑行。现只有真 True。
2. **模型直构垃圾崩面/骑行**：ReleaseInfo files 垃圾崩 to_dict、
   channel banana 照收；CheckResult status 字符串崩 .value；
   ApplyResult 负计数/pruned 裸串逐字拆；DataGuardReport dict
   issue 崩。现直构全判定，枚举串归一、垃圾 ValueError；
   sha/size/signature 垃圾保留下载层既有拒绝口径，to_dict 清洗
   不骑行不假报有签名。
3. **查版间隔 NaN/inf**：env/handler/seed 间隔 NaN、inf、巨值
   照收，initial_delay NaN 崩、force="false" 真值播种。现有限
   封顶判定，force 只认真 True。
4. **通知假成功**：notify ok="false" 读已通知、dict 行原样骑行、
   channel/detail 容器 repr。现清洗行，ok 只有真 True。
5. **通道显式假值被吞**：eligible 显式 channel=""/0/False 当缺失
   推断；版本容器 str() repr 进 IPC；裁决非 True 照收。现显式
   原值进判定、版本只认文本、裁决只认真 True。

## 验证
守卫先红 6 后绿 6 passed；upgrade+download+dataguard 守卫
19 passed（--noconftest 高载如实标注，终态以 CI 为准）。
api/cli 回归 37 passed、8 红为本机缺 Go 引擎二进制环境红
（GoEngineUnavailable，既有登记，非本批引入）。ruff F,E9 净。

## 残留
存量坏行不回写（删数据待 Hughes 批）；manager/orchestrator
内部编排形状归各自批次；真升级/真签名/Windows 真机未验。

## 续批 b（orchestrator 编排残留面）
判定扩唯一权威 `src/common/upgrade_value.py`
（judged_port/judged_path_text/clean_journal_data/
clean_commit_marker/clean_request/clean_mapping），探针先实证。
1. **journal 垃圾崩/骑行**：events 裸串 update 崩、phase 容器、
   gateway_pid/port/attempt 垃圾、token 字段原样落盘回显。
   现白名单清洗（已知字段判定、events 逐行清洗、敏感键不留），
   update 字段同判定，summary 只出清洗值。
2. **commit 标记假冒**：load 不查 schema，evil 标记照认；
   write payload 可覆盖 schema/committed_at 并骑行 token。
   现 schema 必须精确、权威字段后写覆盖、只留版本/备份/health 清洗。
3. **请求文件垃圾**：read 只查 schema，version/port/python/app_root
   垃圾照进编排；write 容器 version/python 照落盘、port bool/99999
   照收、NaN 崩。现读写同判定，垃圾读 None、写 ValueError。
4. **端口垃圾**：recorded_gateway_port True→1、99999、3.9→3、-1、
   env 99999 照回。现只认 1-65535 真整数/数字串，垃圾回退 8080。
5. **needs_recovery/Busy 崩与 repr**：非 dict 崩、phase 容器 repr
   进错误。现判定读 False/未知，不回吐。

验证：守卫先红 5 后绿 5；orchestrator+upgrade-check 前批+本批
23 passed（--noconftest 高载如实，终态以 CI 为准）；ruff F,E9 净。
残留：存量坏行读面清洗不回写（删数据待 Hughes 批）；manager
内部编排归各自批次；真升级/Windows 真机未验。

## 续批 c（manager 配置/入口/读面残留面）
判定扩唯一权威 `src/common/upgrade_value.py`
（judged_byte_cap/judged_path_sequence/clean_status_data/
clean_check_state/clean_notify_results/clean_backup_migration），
探针先实证。
1. **降级旗标假值放行**：`allow_same_or_downgrade="false"`/
   `allow_data_downgrade="false"` 真值照放行，CLI `bool()` 强转
   同样绕过。现配置判定只有真 True，CLI 原值进判定。
2. **裸串路径表逐字拆**：`install_roots="src"` 拆 s/r/c，
   protected/extra 同理，容器条目 repr 骑行。现裸串是一个
   路径，垃圾条目/空 install_roots 拒绝。
3. **配置垃圾崩/骑行**：字节上限 NaN/负数/字符串/天文照收，
   app/data/backup/state 容器 Path() 裸崩，public_key/source/
   self_check 容器照存。现入口判定 ValueError 不回吐。
4. **状态/检查记录篡改崩骑行**：status/last_check 非 dict
   原样回吐致 `_set_status`/`annotate` 崩，字段容器/敏感键
   骑行，`notified="false"` 读已通知、notify_results 裸串
   逐字拆。现读面白名单清洗，旗标只认真 True。
5. **迁移记录篡改骑行**：schema 不查、计数垃圾、token 字段
   原样进 backup_summary。现 schema 精确、计数判定、敏感
   键不留。
6. **检查入口形状**：trigger 容器 repr 落盘，source 描述
   容器崩 CheckResult，load ok/offline="false" 真值读，
   manifest 非 dict/reason 容器崩，is_remote="false" 读远端、
   manifest_sha256 容器读已固定哈希绕签名要求。现全判定
   fail-closed，固定哈希须真 sha256。

验证：守卫先红 7 后绿 7；upgrade a/b/c+selfcheck 守卫
24 passed；cli/backup_root/weekly 回归 24 passed、4 红为
Go 引擎二进制缺失既有环境（--noconftest 高载如实，终态
以 CI 为准）。残留：存量坏行读面清洗不回写（删数据待
Hughes 批）；真升级/真签名/Windows 真机未验。

## 续批 d（HTTP api 残留面）
判定扩唯一权威 `src/common/upgrade_value.py`
（judged_bounded_text/judged_optional_bounded_text/clean_api_check/
clean_operation_record/clean_member_backup），探针先实证。
1. **请求形状**：mode="banana" 静默当同步升级、version/backup_id
   十万字照收、backup_id 路径穿越照进。现 mode 只认
   synchronous/orchestrated（空读同步），version/backup_id
   上限 128，backup_id 只认平标识。
2. **检查结果骑行**：_sanitize 非 dict 崩、token/容器字段原样
   回吐。现白名单清洗，敏感/未知键不留，offline 只认真 True。
3. **操作行崩/骑行**：非 dict 崩、容器 id/reason repr（含
   secret）进管理员与成员视图。现有界文本清洗，垃圾读 None/空。
4. **成员视图假值**：available="false" 读 enabled True，ok/
   update_available/source_configured 假值串骑行，backup/error
   非 dict 崩。现旗标只认真 True，非 dict 不崩不骑行。
5. **状态载荷垃圾崩/假更新**：manager 返回非 dict/容器字段崩
   或 repr 骑行，latest 容器触发 VersionReadError 崩且回吐，
   backup/separation token 骑行，channel/source 容器骑行。
   现全判定清洗，缺版本不假报有更新。
6. **主体/版本错误回吐**：viewer subject 容器 str() 成假主体，
   版本错误回吐十万字原文。现主体判定文本、错误中性有界。

验证：守卫先红 6 后绿 6；upgrade a/b/c/d+api 回归 36 passed、
3 红为 Go 引擎二进制缺失既有环境（--noconftest 高载如实，
终态以 CI 为准）；ruff F,E9 净。残留：存量坏行读面清洗
不回写（删数据 Hughes 已批，须备份+清单+CI 绿轮）；
真升级/真签名/Windows 真机未验。

## 续批 e（启动门/数据与密钥格式标记残留面）
判定扩唯一权威 `src/common/upgrade_value.py`
（judged_marker_field/parse_marker_json/read_marker_json_file，
version_value.judged_marker_text 委托之不另立副本），探针只
临时目录先实证。
1. **降级假值串放行**：`allow_downgrade="false"`/容器 bool()
   真值读成显式降级，高 schema 数据照启动。现只有真 True，
   数据目录/app_root 路径判定，垃圾 fail-closed 不崩。
2. **gate 直构骑行**：ok="false"/容器 action/supported/version/
   written_by/message 原样进 to_dict。现直构全判定。
3. **标记重复键后者胜**：data-schema version 99 后写 1 读成
   可读、data-format integrity_key 重复后者胜。现标记 JSON
   有界 64KiB、重复键/NaN/Infinity 拒绝、符号链接不跟随、
   非普通文件拒绝。
4. **标记字段无界/错误回吐**：written_by 十万字+换行伪造进
   启动诊断，schema/version/integrity_key 容器 repr（含
   secret）进错误。现字段有界单行判定，错误中性零回吐，
   密钥标记白名单清洗额外键不骑行。
5. **min_version 垃圾 fail-open**：wrapped 标记 min_version=
   banana/篡改 0.0.1 时旧版照启动、app_version 容器读放行。
   现地板首个可读版 0.1.2，版本读不懂拒绝不放行。
6. **报告/打标垃圾崩骑行**：needs_downgrade 非 dict/容器/
   "false"/负数 rows_signed 崩或真值，stamp_key_format 容器
   app_version repr 落盘，detect 无界整读密钥文件，登记表
   无界读。现全判定，detect 只读文件头，登记表有界。

验证：守卫先红 5 后绿 5；upgrade a/b/c/d/e+startup_guard+
key_format_rollback+compat 守卫 62 passed，version 守卫
11 passed（--noconftest 高载如实，终态以 CI 为准）；
ruff F,E9 净。残留：存量坏行读面清洗不回写不删（Hughes
已批，须备份+清单+CI 绿轮）；真升级/Windows 真机未验。
