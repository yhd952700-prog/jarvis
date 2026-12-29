# RESTORE-CHECK 20261226
恢复残留面形状判定唯一权威 src/common/restore_value.py（委托 upgrade/backup）。
- e11 restore_items：时间窗真 ISO 判定（垃圾/倒置 400）、容器 created_at/id/trigger/action/bot_id 不 repr 骑行、dry_run 直构赋值只有真 True 演练。
- a2a：restore_latest dry_run 判定、restore_backup_by_id id/collection 判定（路径穿越拒）、演练记录清洗（ok 只有真 True）、恢复/回滚 success 只有真 True。
- cloud restore_snapshot：snapshot_id/passphrase/actor 判定后才加载。
未验：CI 终态、全量 conftest、常驻旧树、真账号恢复、Windows 真机。

续批 b（restore-check-b）：CLI 恢复计划/回收站记录/项目恢复形状，判定扩 restore_value 唯一权威（judged_sources/entry_size/entry_path/restore_id/clean_trash_record）。
- CLI restore_backup 入口：容器 backup_id/sources/target/password 整单拒绝不回吐、裸串 sources 是一个源不逐字拆、穿越 id 拒。
- _plan_restore：exists/deleted/from_parent 只有真 True（"false" 不假存在/不假墓碑）、files 非 dict 跳过不崩、size 垃圾/负数条目跳过不假字节、容器 selected/path 绝不 repr 当落盘路径或回显、包内源机根路径判定。
- 回收站：_read_trash_record 读面清洗，容器 account/space/path/stored_name 绝不 repr 骑行进可见性/列表/恢复，垃圾 deleted_at 读 None；backup_id 只认真文本。
- 项目：get/exists/archive/restore/delete/add_goal/remove_goal id 判定（不可哈希不崩），存量非 dict 行/非 list goal_ids fail-closed。
未验：CI 终态、全量 conftest、常驻旧树、真账号恢复、Windows 真机。

续批 c（restore-check-c 20261227）：backup_manager.restore_backup
归档内形状 + 父链 + 篡改 meta，判定扩 restore_value 唯一权威
（parse_archive_json/clean_archive_data）。
- 归档旗标只有真 bool：deleted="false" 不删真文件、exists="false"
  不恢复、from_parent="false" 不假成功、sqlite="false" 不删
  sidecar；任一垃圾整包拒绝（写第一个文件之前）。
- 容器 content 绝不 repr 落盘、size bool/串不冒充、未知 type
  不假成功、非 dict data/files 不崩不回吐、重复 JSON 键/
  NaN/Infinity 整包拒绝、归档读/解压 2GiB 有界。
- 父链环/深度≥64 拒绝不递归崩；篡改 meta（容器 file_path、
  裸串 sources、compressed="false"）用时复判定，报错中性
  不回吐归档内容/路径。
未验：CI 终态、全量 conftest、常驻旧树、真账号恢复、Windows 真机。

续批 d（restore-check-d 20261227）：CLI 暂存/提交/回滚/verify
残留面，判定扩 restore_value 唯一权威（judged_commit_pairs/
judged_stage_plan/judged_rollback_shapes/judged_concrete_path）。
- 提交预检：stage 须普通文件非链接、final 绝非链接/目录
  （copy2 跟随 final 链接曾覆写目录外文件、stage 链接曾把
  外部秘密当恢复内容）；写入 O_NOFOLLOW；中途失败自回滚
  本次新建，绝不留半恢复（旧版 created 清单随异常丢失）。
- 暂存：计划 exact 判定，sqlite 只有真 True 删 sidecar
  （"false" 曾误删 WAL），暂存子目录/文件预置链接拒绝。
- 回滚：只删普通文件/真空目录，链接与真目录不删，垃圾
  清单清洗不崩。
- verify：id/口令先判定不回吐（容器 id 曾 repr secret），
  篡改 meta file_path/checksum/size/encrypted 复判定，
  归档须普通文件非链接；恢复 meta 路径不再回吐。
未验：CI 终态、全量 conftest、常驻旧树、真账号恢复、Windows 真机。

续批 e（restore-check-e 20261227）：restore_value 本体残留
exact/secret/隐形/无界形状，判定仍归唯一权威（secret 形委托
session_value、Windows 别名委托 path_value、sha256 委托
download_value，无第二判定）。
- evil 子类钩子造形全堵：str 子类 strip/eq/hash 造 admin/auto、
  list 子类迭代造源、dict 子类 get 造 id、int 子类比较造尺寸，
  现全 exact 类型，钩子永不运行。
- secret/隐形骑行：secret 形与 CGJ/变体选择符/tag/bidi/非字符
  进源/id/条目路径/回收站/演练记录/证据名/归档源与相对路径/
  落点名，现拒绝或读空；ZWNJ/ZWJ 与正文 emoji 变体选择符保留。
- 影子身份：NFD/NFC 与 NBSP 拼写同一视觉名此前是两个源/文件/
  落点，现 canonical 折叠去重或整单拒绝；提交同 stage 双落点、
  暂存重复落点拒绝。
- 假日期/未来行：演练 at="banana" 与未来 deleted_at/created_at
  此前照呈现/入窗，现真日期判定、未来读空/不入窗。
- 归档对账：base64 须真可解码且 size/sha256 与解码字节一致
  （假哈希/垃圾 b64 此前拖到写一半才暴露）、machine_bound 只认
  生产者 {"file"}/{"env"} 形状、相对路径 Windows 别名/保留名
  段校验期拒绝；回滚 existed 扫描封顶 100000。
未验：CI 终态、全量 conftest、常驻旧树、真账号恢复、Windows 真机。

续批 f（restore-check-f 20261227）：恢复残留影子/隐形/一致性
形状，判定仍归唯一权威 restore_value（影子折叠委托
principal_names.shadow_fold_text、secret 形委托 session_value）。
- 影子身份：全角/NBSP/多空格拼写此前是第二个源/id/集合，现
  NFKC 一身份去重、集合影子词读真值；混排同形（西里尔 а+Latin）
  与盲文空白/Hangul 填充后缀拒绝，纯非拉丁名/café/★/中文保留；
  2000 空格填充的合法名不再被原始长度误杀（有界 8192）。
- 保留/无实质：role:/principal:/human:（含全角影子）、
  global_legacy/__unassigned__、纯标点此前照作 id/源/space，
  现拒绝；归档 encoding 纯标点/全角、machine_bound 全角 env
  名拒绝（生产者拼写为准）。
- 分隔拆分 secret：sk-|<token>/s.k.-<token>/sk_-<token> 此前
  绕 exact 扫描进源/路径/演练消息，现 compact+相邻 token 窗口
  同判，docs/guide 良性保留。
- 一致性/无界：回收站巨 int deleted_at 崩 OverflowError、-0.0
  非规范，现界先判归一；证据共享 DAG 无界展开挂死、影子
  at/ok/extra 键藏假戳与第二字段、-0.0 ratio，现节点预算+
  影子键整份拒绝；演练台账 1000 垃圾尾行遮住真行、回滚垃圾
  前缀遮住真路径且扫描无界，现 有界扫描越过垃圾。
未验：CI 终态、全量 conftest、常驻旧树、真账号恢复、Windows 真机。
存量坏行读面清洗不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）。

续批 i（restore-check-i 20261228）：实体/注入/QP 身份、编码词表、
归档影子键与内容对账，判定仍归 restore_value 唯一权威（解码委托
protocol+threat、身份形状委托 principal_names、敏感键委托 event）。
- 实体/注入/表意句点/Unicode 连字符/QP/percent 身份第二账本拒绝；
  AT&T/café/docs/guide/100% coverage/mary-ann 保留。
- 编码词表读真词：collection/type/status/encryption_format。
- 归档编码影子键（data/exists/type）拒绝，顶层/来源/条目 secret
  额外字段拒绝，缺席来源带文件载荷拒绝，实体 rel 路径拒绝。
- 内容对账：双 content 拼写拒绝，legacy text content 与
  size/sha256 对账（此前只核 content_b64）。
- 演练编码影子 ok 键与嵌套 secret 额外字段读未通过；证据编码
  ok 键矛盾拒绝。路径实体/QP/变体斜杠点穿越拒绝。
未验：CI 终态、全量 conftest、常驻旧树、真账号恢复、Windows 真机。

续批 j（restore-check-j 20261228）：变体/包裹/同义词命名空间
身份第二账本、标注 PII 照骑元数据、包裹词表读未知、变体
路径、大小写重复源。判定仍归 restore_value 唯一权威（变体
委托 catalog、overlay/命名空间委托 principal、PII 委托
redaction、影子词委托 retention，不另立副本）。
- alice•bob/alice⁄bob/[alice]/«alice»/覆盖线/subject:alice
  等今后拒绝；alice.bob/mary-ann/café/read:docs 保留。
- 身份证号/手机号/voter id/取件码标注值今后不进演练
  message/证据/extra 元数据；文件 content 本体不判 PII。
- [auto]/aut0/auto。/[file]/[passed] 今后读真词；填充
  字形词表仍拒绝。
- a•b.txt/a⧸b.txt 变体路径、[content] 影子键、大小写
  重复源今后拒绝/去重。
未验：CI 终态、全量 conftest、常驻旧树、真恢复、Windows 真机。

续批 k（restore-check-k 20261228）：裸邮箱身份被拒、leet 影子
归档键照骑、目录/缺席字段未判定、全角时间戳读未知、ADS/
尾点路径与暂存路径未判定。判定仍归 restore_value 唯一权威
（影子词委托 retention，不另立副本）。
- alice@example.com 裸邮箱身份今后保留（principal 定版）；
  标注邮箱仍拒绝，展示/extra 面 PII 仍单独判定。
- c0ntent/3xists/typ3/d4ta 等 leet 影子已知键今后整包拒绝。
- 目录/缺席 path、size_bytes、file_count 今后判定并与 files
  对账；条目 exists/type 矛盾与垃圾 modified 今后拒绝。
- 全角数字/冒号时间戳今后读真时间。
- a.txt:evil ADS、尾点/尾空格段、变体暂存路径今后拒绝；
  C:/dir/a.txt 盘符保留。
未验：CI 终态、全量 conftest、常驻旧树、真恢复、Windows 真机。

续批 l（restore-check-l 20261228）：同义词/非 ASCII 命名空间与
leet 保留第二身份、bank/pin/点斜杠/leet 标注照骑展示/extra/
路径段、裸邮箱展示被拒、leet 影子源双存、深层/垃圾前缀
secret extra 照骑。判定仍归 restore_value 唯一权威（同义词/
leet/标注委托 mascot、非 ASCII 命名空间与影子源委托 grant，
不另立副本）。
- account:alice/human密alice/role😀alice/nu11/gl0bal_legacy
  等今后拒绝；unknown/null/read:docs/llama3:8b/café/
  alice密bob/裸邮箱保留。
- bank_account-<数字>/pin code 1234/magic.link.<值>/
  magic_1ink-<值> 今后不进 id/展示/extra/证据/路径段；
  pin count/bank account explained 散文与裸邮箱展示保留。
- alice/4lice 源今后一身份首拼写胜，归档影子源整包拒绝。
- 深层嵌套与 1000 条垃圾前缀后的 secret extra 今后拒绝
  （节点预算封顶）。
未验：CI 终态、全量 conftest、常驻旧树、真恢复、Windows 真机。

续批 m（restore-check-m 20261228）：空格 token 命名空间/leet
第二身份照骑源/回收站/归档源与 extra 键、空格与全角分隔
路径段、粘连标注空格形照骑展示。判定仍归 restore_value
唯一权威（空格 token 委托 grant、粘连标注修在 mascot 唯一
权威，不另立副本）。
- lead human密alice/team nu11/teacher account:alice 今后
  拒绝；Alice Smith/café ★/read:docs guide/裸邮箱保留。
- docs/lead human密alice.txt 与 alice：bob/alice－bob/
  alice＿bob/alice．bob 全角分隔段今后拒绝；ASCII 连字符/
  下划线/点、逗号名、纯 CJK 名保留。
- credit score750/magic link<值>/pin code1234/
  bank account<数字> 今后不进展示；token count 5/
  bank account explained/credit score explained 散文保留。
未验：CI 终态、全量 conftest、常驻旧树、真恢复、Windows 真机。
