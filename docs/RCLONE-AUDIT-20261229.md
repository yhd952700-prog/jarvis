# Rclone 巡逻审计登记（2026-12-29）

巡逻类别：备份/云同步（队列 146 清后按类巡逻发现，队列与既有 journal 无 rclone，不重复；不宣称全球完整）。
对象：rclone/rclone，约 6.2 万星（2026-12-29 公开快照），Go，rsync for cloud storage，70+ 后端，copy/sync/bisync/move、校验和、crypt 加密远端、mount/serve。
许可证：MIT（多源核实，LICENSE/COPYING 原文逐字未验如实标注），可直接用保留声明；本批只学设计未复制代码，未安装未运行未克隆未碰真实账号。贸易只是其中要干的活，不单列核心。

## 三堆
- 已有更强：审批门/对外必问、Space 隔离、无默认模型、花费上限、遥测默认关、localhost 绑定、备份判定（backup_value 既有 manifest/passphrase/offsite 审批形状）。
- 缺且值得学（已落地）：云文件同步准入判定 `backup_value.judged_cloud_file_sync/cloud_file_sync_may_run` 唯一权威——具名 Space、只许注册远端、模式只许 copy/sync/bisync/move、破坏性模式（sync 删目的地/bisync 双向删/move 删源）先 dry-run、任何删除须主人批准、校验和必验、上传前加密、凭证须主人批准、垃圾读 None 永不跑。同步不是备份，写死在判定里。
- 不学：整套 rclone 当第二同步/备份权威、mount 云盘当本地盘默认、serve 对外暴露、config 明文凭证、sync 当备份宣传、未审后端全开。
- 登记触发：远端注册表由真连接生成、删除比例上限、带宽/并发有界、crypt 密钥托管、bisync 冲突策略、恢复演练，待真云同步接线。

## 七帽自嘲 + 承诺 + 盲抽
七帽：主人分身（今天云同步还开不了）、对手作者附体（62k 星真同步真用户）、证据法官（判定≠接通）、一年后维护者、红队（sync 误删面）、付费客户（不为判定掏钱）、路边野狗（看得出没装）。
承诺：真云同步随真后端切换复核，估计 2026-12-31 至 2027-01-02 挂墙不变，本批不算还。
盲抽：bisync 全批准 run、copy 带删除未批准具名拒、空 Space 拒未命名。
未验：LICENSE 原文逐字、CI 终态、全量 conftest、真云同步接线、Windows 真机、对方运行时、Hughes 目检。
